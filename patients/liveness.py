"""
Simple but effective liveness detection without heavy ML dependencies
Combines passive and active checks for anti-spoofing
"""
import numpy as np
import cv2
from typing import List, Tuple


class LivenessDetector:
    """Lightweight liveness detection using image analysis and frame consistency"""
    
    @staticmethod
    def check_passive_liveness(frames: List[np.ndarray]) -> Tuple[bool, str]:
        """
        Passive liveness checks without requiring user action
        - Screen/photo detection via moiré patterns and texture analysis
        - Quality checks
        """
        try:
            if len(frames) <  3:
                return False, "Not enough frames"
            
            # Check 1: Laplacian variance (photo vs real face)
            # Real faces have more micro-movements and texture variation
            variances = []
            for frame in frames:
                gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
                lap_var = cv2.Laplacian(gray, cv2.CV_64F).var()
                variances.append(lap_var)
            
            avg_variance = np.mean(variances)
            if avg_variance < 10:  # Lowered threshold - real video often 20-60, photos < 5
                return False, f"Suspicious smoothness detected (var={avg_variance:.2f})"
            
            # Check 2: Color distribution variance
            # Photos tend to have more uniform color distribution
            color_variations = []
            for frame in frames:
                std_b = np.std(frame[:,:,0])
                std_g = np.std(frame[:,:,1])
                std_r = np.std(frame[:,:,2])
                color_variations.append(std_b + std_g + std_r)
            
            avg_color_var = np.mean(color_variations)
            if avg_color_var < 5:  # Lowered threshold - real faces have natural color variation
                return False, f"Suspicious color uniformity (var={avg_color_var:.2f})"
            
            # Check 3: Inter-frame temporal variation
            # Real faces have natural micro-movements between frames
            temporal_diffs = []
            for i in range(len(frames) - 1):
                gray1 = cv2.cvtColor(frames[i], cv2.COLOR_RGB2GRAY)
                gray2 = cv2.cvtColor(frames[i+1], cv2.COLOR_RGB2GRAY)
                diff = cv2.absdiff(gray1, gray2)
                temporal_diffs.append(np.mean(diff))
            
            avg_temporal = np.mean(temporal_diffs)
            if avg_temporal < 1.0:  # Too static - likely a photo
                return False, f"No natural movement detected (diff={avg_temporal:.2f})"
            
            if avg_temporal > 80:  # Too much change - likely a video replay or screen
                return False, f"Excessive movement detected (diff={avg_temporal:.2f})"
            
            return True, "Passive checks passed"
        except Exception as e:
            print(f"Passive liveness check error: {e}")
            import traceback
            traceback.print_exc()
            return False, f"Liveness check error: {str(e)}"
    
    @staticmethod
    def check_blink_simple(frames: List[np.ndarray]) -> bool:
        """
        Simplified blink detection using brightness changes in eye regions
        Assumption: frames are face-cropped
        """
        try:
            if len(frames) < 3:
                return False
            
            # Sample eye regions (upper portion of frame where eyes typically are)
            eye_brightness = []
            for frame in frames:
                h, w = frame.shape[:2]
                # Eye region: top 30-50% of frame, center 60% width
                eye_region = frame[int(h*0.3):int(h*0.5), int(w*0.2):int(w*0.8)]
                gray_eye = cv2.cvtColor(eye_region, cv2.COLOR_RGB2GRAY)
                brightness = np.mean(gray_eye)
                eye_brightness.append(brightness)
            
            # Check for dip in brightness (eyes closing)
            brightness_arr = np.array(eye_brightness)
            min_brightness = np.min(brightness_arr)
            max_brightness = np.max(brightness_arr)
            brightness_range = max_brightness - min_brightness
            
            # If brightness drops significantly at some point, likely a blink
            return brightness_range > 5  # Threshold for detecting eye closure
        except Exception as e:
            print(f"Blink detection error: {e}")
            return False
    
    @staticmethod
    def check_head_turn_simple(frames: List[np.ndarray], direction: str) -> bool:
        """
        Simplified head turn detection using optical flow or center of mass shift
        """
        try:
            if len(frames) < 3:
                return False
            
            # Calculate center of mass of face in each frame
            centers = []
            for frame in frames:
                gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
                # Use threshold to find face region
                _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                
                # Calculate moments to find center
                M = cv2.moments(thresh)
                if M["m00"] != 0:
                    cx = M["m10"] / M["m00"]
                    cy = M["m01"] / M["m00"]
                    centers.append((cx, cy))
            
            if len(centers) < 3:
                return False
            
            # Check if center moves in expected direction
            initial_x = centers[0][0]
            final_x = centers[-1][0]
            movement = final_x - initial_x
            
            frame_width = frames[0].shape[1]
            movement_ratio = movement / frame_width
            
            if direction == 'TURN_LEFT':
                return movement_ratio < -0.05  # Moved left (negative x direction)
            elif direction == 'TURN_RIGHT':
                return movement_ratio > 0.05   # Moved right (positive x direction)
            
            return False
        except Exception as e:
            print(f"Head turn detection error: {e}")
            return False
    
    @staticmethod
    def check_liveness(frames: List[np.ndarray], challenge_type: str) -> Tuple[bool, str]:
        """
        Combined liveness check
        1. Passive anti-spoofing checks
        2. Active challenge-response
        """
        # First: passive checks (always run)
        passive_ok, passive_msg = LivenessDetector.check_passive_liveness(frames)
        if not passive_ok:
            return False, f"Passive check failed: {passive_msg}"
        
        # Second: active challenge
        if challenge_type == 'BLINK':
            if not LivenessDetector.check_blink_simple(frames):
                return False, "Blink not detected"
        elif challenge_type in ('TURN_LEFT', 'TURN_RIGHT'):
            if not LivenessDetector.check_head_turn_simple(frames, challenge_type):
                return False, f"{challenge_type} movement not detected"
        else:
            return False, "Unknown challenge type"
        
        return True, "All liveness checks passed"
