
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Max
from django.db import transaction
from django.contrib import messages
from django.utils import timezone

from .models import Patient, DEPARTMENT_CHOICES


DOCTOR_LIST = {
    'General Medicine': ['Dr. Arun', 'Dr. Meera', 'Dr. Rahul'],
    'Cardiology': ['Dr. Anjali', 'Dr. Vishnu'],
    'Orthopedics': ['Dr. Suresh', 'Dr. Nisha'],
    'Pediatrics': ['Dr. Priya', 'Dr. Kiran'],
    'Dermatology': ['Dr. Divya', 'Dr. Akhil'],
    'ENT': ['Dr. Neethu', 'Dr. Manoj'],
    'Dental': ['Dr. Fathima', 'Dr. Nikhil'],
    'Gynecology': ['Dr. Lakshmi', 'Dr. Anu'],
}


def register_patient(request):
    today = timezone.localdate()

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        age = request.POST.get('age', '').strip()
        phone = request.POST.get('phone', '').strip()
        department = request.POST.get('department', '').strip()
        doctor = request.POST.get('doctor', '').strip()

        errors = []

        if not name:
            errors.append('Patient name is required.')

        try:
            age = int(age)
            if age < 1 or age > 120:
                errors.append('Enter a valid age.')
        except (ValueError, TypeError):
            errors.append('Enter a valid age.')
            age = None

        if not phone.isdigit() or not (10 <= len(phone) <= 15):
            errors.append('Enter a valid phone number.')

        if department not in dict(DEPARTMENT_CHOICES):
            errors.append('Please select a valid department.')

        valid_doctors = DOCTOR_LIST.get(department, [])

        if doctor not in valid_doctors:
            errors.append('Please select a valid doctor.')

        if errors:
            return render(request, 'queuecare/register.html', {
                'departments': DEPARTMENT_CHOICES,
                'doctor_list': DOCTOR_LIST,
                'errors': errors,
                'form_data': request.POST,
            })

        last_token = Patient.objects.filter(
            token_date=today
        ).aggregate(Max('token_number'))['token_number__max']

        next_token = (last_token or 0) + 1

        patient = Patient.objects.create(
            name=name,
            age=age,
            phone=phone,
            department=department,
            doctor=doctor,
            token_number=next_token,
            token_date=today,
        )

        return render(request, 'queuecare/success.html', {
            'patient': patient,
        })

    return render(request, 'queuecare/register.html', {
        'departments': DEPARTMENT_CHOICES,
        'doctor_list': DOCTOR_LIST,
    })


def dashboard(request):
    today = timezone.localdate()

    all_patients = list(
        Patient.objects.filter(
            token_date=today
        ).order_by('token_number')
    )

    active_statuses = ['Waiting', 'In Progress']

    for patient in all_patients:
        patient.patients_ahead = sum(
            1 for other in all_patients
            if other.token_number < patient.token_number
            and other.status in active_statuses
        )

    current_serving = next(
        (p for p in all_patients if p.status == 'In Progress'),
        None
    )

    search_query = request.GET.get('q', '').strip()
    filtered_patients = all_patients

    if search_query:
        token_query = search_query.lstrip('#').strip()

        filtered_patients = [
            patient for patient in filtered_patients
            if (
                search_query.lower() in patient.name.lower()
                or search_query in patient.phone
                or (
                    token_query.isdigit()
                    and patient.token_number == int(token_query)
                )
            )
        ]

    selected_department = request.GET.get('department', '').strip()

    if selected_department in dict(DEPARTMENT_CHOICES):
        filtered_patients = [
            patient for patient in filtered_patients
            if patient.department == selected_department
        ]
    else:
        selected_department = ''

    selected_status = request.GET.get('status', '').strip()

    allowed_statuses = [
        'Waiting',
        'In Progress',
        'Completed',
        'Cancelled',
    ]

    if selected_status in allowed_statuses:
        filtered_patients = [
            patient for patient in filtered_patients
            if patient.status == selected_status
        ]
    else:
        selected_status = ''

    context = {
        'patients': filtered_patients,
        'total_patients': len(all_patients),
        'waiting_count': sum(p.status == 'Waiting' for p in all_patients),
        'progress_count': sum(p.status == 'In Progress' for p in all_patients),
        'completed_count': sum(p.status == 'Completed' for p in all_patients),
        'current_serving': current_serving,
        'departments': DEPARTMENT_CHOICES,
        'search_query': search_query,
        'selected_department': selected_department,
        'selected_status': selected_status,
        'filtered_count': len(filtered_patients),
    }

    return render(request, 'queuecare/dashboard.html', context)


def call_next_patient(request):
    if request.method != 'POST':
        return redirect('dashboard')

    today = timezone.localdate()

    with transaction.atomic():

        current_serving = Patient.objects.select_for_update().filter(
            token_date=today,
            status='In Progress'
        ).order_by('token_number').first()

        if current_serving:
            messages.warning(
                request,
                f'Token #{current_serving.token_number} is still in progress. Complete that consultation first.'
            )
            return redirect('dashboard')

        next_patient = Patient.objects.select_for_update().filter(
            token_date=today,
            status='Waiting'
        ).order_by('token_number').first()

        if next_patient is None:
            messages.info(request, 'There are no waiting patients in the queue.')
            return redirect('dashboard')

        next_patient.status = 'In Progress'
        next_patient.save(update_fields=['status'])

        messages.success(
            request,
            f'Patient {next_patient.name} (Token #{next_patient.token_number}) is now being served.'
        )

    return redirect('dashboard')


def update_patient_status(request, patient_id):
    if request.method == 'POST':
        patient = get_object_or_404(
            Patient,
            id=patient_id,
            token_date=timezone.localdate()
        )

        new_status = request.POST.get('status')

        allowed_statuses = [
            'Waiting',
            'In Progress',
            'Completed',
            'Cancelled',
        ]

        if new_status in allowed_statuses:
            patient.status = new_status
            patient.save()

    return redirect('dashboard')


def track_patient(request):
    patient = None
    error = None

    if request.method == 'POST':
        token_number = request.POST.get('token_number', '').strip()
        phone = request.POST.get('phone', '').strip()

        try:
            token_number = int(token_number)

            if token_number < 1:
                raise ValueError

            patient = Patient.objects.filter(
                token_date=timezone.localdate(),
                token_number=token_number,
                phone=phone
            ).first()

            if patient is None:
                error = 'Invalid token number or phone number.'

            else:
                active_statuses = ['Waiting', 'In Progress']

                patient.patients_ahead = Patient.objects.filter(
                    token_date=timezone.localdate(),
                    token_number__lt=patient.token_number,
                    status__in=active_statuses
                ).count()

        except (ValueError, TypeError):
            error = 'Please enter a valid token number.'

    return render(request, 'queuecare/track_patient.html', {
        'patient': patient,
        'error': error,
    })

def queue_display(request):
    today = timezone.localdate()

    current_serving = Patient.objects.filter(
        token_date=today,
        status='In Progress'
    ).order_by('token_number').first()

    next_patients = Patient.objects.filter(
        token_date=today,
        status='Waiting'
    ).order_by('token_number')[:5]

    context = {
        'current_serving': current_serving,
        'next_patients': next_patients,
        'today': today,
    }

    return render(request, 'queuecare/queue_display.html', context)
def home(request):
    return render(request, 'queuecare/home.html')