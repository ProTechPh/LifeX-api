from rest_framework import permissions
from accounts.models import User


class IsNotITAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role != User.Role.IT_ADMIN)


class IsReceptionistOrNurseOrDoctor(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role in [
            User.Role.RECEPTIONIST, User.Role.NURSE, User.Role.DOCTOR
        ])


class IsPatientOrClinical(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role in [
            User.Role.PATIENT, User.Role.RECEPTIONIST, User.Role.NURSE, User.Role.DOCTOR
        ])