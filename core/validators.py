"""
Shared validation utilities for inspection and pairing flows.
Centralizes center validation and subject fetching logic to avoid duplication.
"""
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from inspection.models import InspectionCenter, Session
from core.models import CenterRegistration, Subject


def validate_inspection_center_details(center_name, exam_year, exam_class_id, subject_id):
    """
    Validates inspection center details and returns the InspectionCenter object.
    
    Args:
        center_name (str): Name of the inspection center
        exam_year (int): Exam year
        exam_class_id (int): Exam class ID
        subject_id (int): Subject ID
    
    Returns:
        InspectionCenter: The validated inspection center object
    
    Raises:
        ValueError: If validation fails
    """
    try:
        # Convert to proper types
        exam_year = int(exam_year)
        exam_class_id = int(exam_class_id)
        subject_id = int(subject_id)
    except (ValueError, TypeError) as e:
        raise ValueError('Invalid data provided. Please check your inputs.')

    # Try to get the inspection center
    inspection_center = InspectionCenter.objects.filter(
        name=center_name,
        exam_year=exam_year,
        exam_class_id=exam_class_id,
        subject_id=subject_id
    ).first()

    if not inspection_center:
        raise ValueError(
            'No inspection center found with these details. Please verify your information.'
        )

    return inspection_center


def get_subjects_by_exam_class_data(exam_class_id, exam_year=2025):
    """
    Fetches unique subjects for a given exam class and year.
    
    Args:
        exam_class_id (int): Exam class ID
        exam_year (int): Exam year (default: 2025)
    
    Returns:
        list: List of dictionaries with subject id, name, and code
    
    Raises:
        ValueError: If exam_class_id is missing
    """
    if not exam_class_id:
        raise ValueError('Exam class ID is required')

    try:
        exam_class_id = int(exam_class_id)
        exam_year = int(exam_year)
    except (ValueError, TypeError) as e:
        raise ValueError('Invalid exam class ID or year provided')

    try:
        # Get unique subjects that have registrations for this exam class and year
        subjects = CenterRegistration.objects.filter(
            exam_class_id=exam_class_id,
            exam_year=exam_year
        ).values(
            'subject_id',
            'subject__name',
            'subject__code'
        ).distinct()

        subject_list = [
            {
                'id': subject['subject_id'],
                'name': subject['subject__name'],
                'code': subject['subject__code']
            }
            for subject in subjects
        ]

        return subject_list
    except Exception as e:
        raise ValueError(f'Error fetching subjects: {str(e)}')
