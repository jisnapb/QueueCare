
from django.db import models
from django.utils import timezone


DEPARTMENT_CHOICES = [
    ('General Medicine', 'General Medicine'),
    ('Cardiology', 'Cardiology'),
    ('Orthopedics', 'Orthopedics'),
    ('Pediatrics', 'Pediatrics'),
    ('Dermatology', 'Dermatology'),
    ('ENT', 'ENT'),
    ('Dental', 'Dental'),
    ('Gynecology', 'Gynecology'),
]

STATUS_CHOICES = [
    ('Waiting', 'Waiting'),
    ('In Progress', 'In Progress'),
    ('Completed', 'Completed'),
    ('Cancelled', 'Cancelled'),
]

CALL_STATUS_CHOICES = [
    ('Not Called', 'Not Called'),
    ('Call Pending', 'Call Pending'),
    ('Called', 'Called'),
    ('Failed', 'Failed'),
]


class Patient(models.Model):

    name = models.CharField(max_length=100)

    age = models.PositiveIntegerField()

    phone = models.CharField(max_length=15)

    department = models.CharField(
        max_length=100,
        choices=DEPARTMENT_CHOICES
    )

    doctor = models.CharField(max_length=100)

    token_number = models.PositiveIntegerField()

    token_date = models.DateField(default=timezone.localdate)

    created_at = models.DateTimeField(auto_now_add=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Waiting'
    )

    call_status = models.CharField(
        max_length=20,
        choices=CALL_STATUS_CHOICES,
        default='Not Called'
    )

    call_sid = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )

    class Meta:
        ordering = ['token_number']
        constraints = [
            models.UniqueConstraint(
                fields=['token_date', 'token_number'],
                name='unique_daily_patient_token'
            )
        ]

    def __str__(self):
        return f"{self.name} - Token {self.token_number}"
