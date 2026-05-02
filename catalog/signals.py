from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from .models import Device, Tracker


def _tracker_reason_for_device_status(status):
    """Map Device.status to Tracker reason (Deploy / Stock / …)."""
    if status == '1':  # Deployed
        return '1'
    if status in ('0', '3'):  # Received, In Stock
        return '2'
    return '1'


def _credate_from_device_created(device):
    """Date for auto-created registration tracker — safe with naive or aware datetimes."""
    created = device.created
    if created is None:
        return timezone.now().date()
    if timezone.is_aware(created):
        return timezone.localdate(created)
    return created.date()


def _create_registration_tracker(device_pk):
    device = Device.objects.select_related('customer__department').get(pk=device_pk)
    if Tracker.objects.filter(equip_id=device_pk).exists():
        return
    credate = _credate_from_device_created(device)
    customer = device.customer
    deptin = customer.department if customer else None
    Tracker.objects.create(
        name=f'Register: {device.hostname}'[: Tracker._meta.get_field('name').max_length],
        credate=credate,
        notes=_tracker_reason_for_device_status(device.status or '0'),
        customer=customer,
        cus2=None,
        deptout=None,
        deptin=deptin,
        equip_id=device_pk,
        equip1=None,
    )


@receiver(post_save, sender=Device)
def create_registration_tracker(sender, instance, created, **kwargs):
    if not created:
        return
    pk = instance.pk
    transaction.on_commit(lambda: _create_registration_tracker(pk))
