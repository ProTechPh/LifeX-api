"""
ID Scan Login Service
Handles ID document verification login using Didit integration
"""
import uuid
from datetime import timedelta
from django.conf import settings
from django.utils import timezone
from django.db.models import Q
from rest_framework.exceptions import ValidationError

from integrations.didit import DiditClient
from patients.models import Patient


class IDScanService:
    """Service for handling ID scan login authentication"""

    @staticmethod
    def initiate_login(callback_url: str = None) -> dict:
        """
        Creates a Didit verification session for login.
        
        Args:
            callback_url: Optional callback URL override
            
        Returns:
            dict: {
                'session_id': str,
                'session_token': str,
                'session_url': str,
                'expires_at': datetime
            }
        """
        if not callback_url:
            callback_url = settings.ID_SCAN_LOGIN_CALLBACK_URL
        
        # Generate unique vendor_data for tracking
        vendor_data = f"login_{uuid.uuid4()}"
        
        # Create Didit session
        client = DiditClient()
        try:
            response = client.create_session(
                workflow_id=settings.DIDIT_LOGIN_WORKFLOW_ID,
                vendor_data=vendor_data,
                callback_url=callback_url
            )
        except Exception as e:
            raise ValidationError(f'Failed to create verification session: {str(e)}')
        
        # Calculate expiry
        expires_at = timezone.now() + timedelta(minutes=settings.ID_SCAN_SESSION_EXPIRY_MINUTES)
        
        # Store session for tracking
        from patients.models import IDScanLoginSession
        IDScanLoginSession.objects.create(
            session_id=response['session_id'],
            session_token=response.get('session_token', ''),
            expires_at=expires_at
        )
        
        return {
            'session_id': response['session_id'],
            'session_token': response.get('session_token', ''),
            'session_url': response['url'],
            'expires_at': expires_at
        }

    @staticmethod
    def verify_and_match(session_id: str) -> dict:
        """
        Retrieves Didit decision and matches patient.
        
        Args:
            session_id: Didit session ID
            
        Returns:
            dict: {
                'user': User,
                'patient_id': str,
                'verification_data': dict
            }
            
        Raises:
            ValidationError: If session invalid, not approved, or no match
        """
        from patients.models import IDScanLoginSession
        
        # Check if session exists and is valid
        try:
            login_session = IDScanLoginSession.objects.get(session_id=session_id)
        except IDScanLoginSession.DoesNotExist:
            raise ValidationError('Invalid session ID')
        
        # Check if session has expired
        if timezone.now() > login_session.expires_at:
            raise ValidationError('Session has expired')
        
        # Check if session has already been used
        if login_session.used_for_login:
            raise ValidationError('Session has already been used for login')
        
        # Check if session has already been used
        if login_session.used_for_login:
            raise ValidationError('Session has already been used for login')
            
        # Retrieve Didit decision
        client = DiditClient()
        try:
            decision = client.retrieve_decision(session_id)
        except Exception as e:
            raise ValidationError(f'Failed to retrieve verification: {str(e)}')
        
        # Check verification status
        status = decision.get('status', '')
        print(f"DEBUG: Didit session={session_id}, status={status}")
        
        if status != 'Approved':
            raise ValidationError(f'ID verification not approved. Status: {status}')
        
        # Extract ID verification data
        id_verifications = decision.get('id_verifications', [])
        if not id_verifications:
            raise ValidationError('No ID verification data found')
        
        id_verification = id_verifications[0]  # Use first verification
        print(f"DEBUG: verification_data={id_verification}")
        
        # Match patient
        patient = IDScanService._match_patient(session_id, id_verification)
        print(f"DEBUG: Matched patient={patient}, user={patient.user}")
        
        # Check if patient has user account
        if not patient.user:
            raise ValidationError('Patient account exists but no user login. Please contact support.')
        
        # Mark session as used
        login_session.used_for_login = True
        login_session.used_at = timezone.now()
        login_session.patient = patient
        login_session.save(update_fields=['used_for_login', 'used_at', 'patient'])
        
        return {
            'user': patient.user,
            'patient_id': str(patient.id),
            'verification_data': {
                'first_name': id_verification.get('first_name'),
                'last_name': id_verification.get('last_name'),
                'date_of_birth': id_verification.get('date_of_birth'),
                'document_type': id_verification.get('document_type'),
            }
        }

    @staticmethod
    def _match_patient(session_id: str, id_verification: dict) -> Patient:
        """
        Internal method to match patient based on ID data.
        
        Matching strategy (in priority order):
        1. Exact match on didit_session_id (if patient registered via Didit)
        2. Match on encrypted ID number + DOB
        3. Fuzzy match on name + DOB
        
        Args:
            session_id: Didit session ID
            id_verification: ID verification data from Didit
            
        Returns:
            Patient object
            
        Raises:
            ValidationError: If no match or ambiguous match
        """
        # Extract data from Didit response
        first_name = (id_verification.get('first_name') or '').strip()
        last_name = (id_verification.get('last_name') or '').strip()
        dob_str = id_verification.get('date_of_birth')  # YYYY-MM-DD
        doc_number = (id_verification.get('document_number') or '').strip()
        personal_number = (id_verification.get('personal_number') or '').strip()
        
        # Parse DOB
        dob = None
        if dob_str:
            try:
                from datetime import datetime
                dob = datetime.strptime(dob_str, '%Y-%m-%d').date()
            except (ValueError, TypeError):
                pass
        
        # Strategy 1: Exact session match
        patient = Patient.objects.filter(didit_session_id=session_id).first()
        if patient:
            return patient
        
        # Strategy 2: ID number + DOB match
        # Try both document_number and personal_number
        id_numbers = [n for n in [doc_number, personal_number] if n]
        
        if id_numbers and dob:
            for id_num in id_numbers:
                # Search by DOB first to narrow down candidates
                candidates = Patient.objects.filter(
                    Q(didit_extracted_dob=dob) | Q(birthdate=dob),
                    didit_id_number__isnull=False
                )
                
                for candidate in candidates:
                    # Compare encrypted ID numbers
                    # The encrypted field will handle comparison
                    if candidate.didit_id_number == id_num:
                        return candidate
        
        # Strategy 3: Fuzzy name + DOB match
        if first_name and last_name and dob:
            candidates = Patient.objects.filter(
                Q(birthdate=dob) | Q(didit_extracted_dob=dob)
            )
            
            best_match = None
            best_score = 0.0
            
            for candidate in candidates:
                # Calculate name similarity
                score = IDScanService._calculate_name_similarity(
                    first_name, last_name, candidate
                )
                
                if score > best_score and score >= 0.85:  # 85% threshold
                    best_match = candidate
                    best_score = score
            
            if best_match:
                return best_match
        
        # No match found
        raise ValidationError('No patient account found matching your ID')

    @staticmethod
    def _calculate_name_similarity(first_name: str, last_name: str, patient: Patient) -> float:
        """
        Calculate name similarity score between ID data and patient record.
        
        Args:
            first_name: First name from ID
            last_name: Last name from ID
            patient: Patient object to compare against
            
        Returns:
            float: Similarity score between 0.0 and 1.0
        """
        # Normalize names
        first_name = first_name.lower().strip()
        last_name = last_name.lower().strip()
        full_name_from_id = f"{first_name} {last_name}"
        
        # Get patient names
        patient_full_name = (patient.full_name or '').lower().strip()
        patient_first = (patient.didit_extracted_first_name or '').lower().strip()
        patient_last = (patient.didit_extracted_last_name or '').lower().strip()
        
        scores = []
        
        # Compare with full_name
        if patient_full_name:
            score = IDScanService._string_similarity(full_name_from_id, patient_full_name)
            scores.append(score)
            
            # Also try reversed order (Last, First)
            reversed_name = f"{last_name} {first_name}"
            score_reversed = IDScanService._string_similarity(reversed_name, patient_full_name)
            scores.append(score_reversed)
        
        # Compare with extracted names
        if patient_first and patient_last:
            patient_full = f"{patient_first} {patient_last}"
            score = IDScanService._string_similarity(full_name_from_id, patient_full)
            scores.append(score)
        
        # Compare individual names
        if patient_first:
            score = IDScanService._string_similarity(first_name, patient_first)
            scores.append(score * 0.5)  # Weight less than full name
        
        if patient_last:
            score = IDScanService._string_similarity(last_name, patient_last)
            scores.append(score * 0.5)  # Weight less than full name
        
        # Return best score
        return max(scores) if scores else 0.0

    @staticmethod
    def _string_similarity(s1: str, s2: str) -> float:
        """
        Calculate string similarity using simple character-based comparison.
        
        Args:
            s1: First string
            s2: Second string
            
        Returns:
            float: Similarity score between 0.0 and 1.0
        """
        if not s1 or not s2:
            return 0.0
        
        # Exact match
        if s1 == s2:
            return 1.0
        
        # Simple Levenshtein-like distance
        # For production, consider using python-Levenshtein library
        s1_set = set(s1.split())
        s2_set = set(s2.split())
        
        if not s1_set or not s2_set:
            return 0.0
        
        intersection = s1_set.intersection(s2_set)
        union = s1_set.union(s2_set)
        
        # Jaccard similarity
        jaccard = len(intersection) / len(union) if union else 0.0
        
        # Also consider character overlap
        s1_chars = set(s1.replace(' ', ''))
        s2_chars = set(s2.replace(' ', ''))
        char_intersection = s1_chars.intersection(s2_chars)
        char_union = s1_chars.union(s2_chars)
        char_similarity = len(char_intersection) / len(char_union) if char_union else 0.0
        
        # Weighted average
        return (jaccard * 0.7) + (char_similarity * 0.3)
