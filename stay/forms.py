from datetime import date
from django import forms
from .catalog import ROOMS
from .models import ContactMessage

ROOM_CHOICES = [(room["slug"], room["name"]) for room in ROOMS]
ROOMS_BY_SLUG = {room["slug"]: room for room in ROOMS}


class ReservationDatesForm(forms.Form):
    check_in = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    check_out = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    room = forms.ChoiceField(choices=ROOM_CHOICES)
    guests = forms.IntegerField(min_value=1, max_value=4, initial=2)

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get("check_in"), cleaned.get("check_out")
        if start and start < date.today():
            self.add_error("check_in", "Choose today or a future check-in date.")
        if start and end and end <= start:
            self.add_error("check_out", "Check-out must be after check-in.")
        room_slug, guests = cleaned.get("room"), cleaned.get("guests")
        room = ROOMS_BY_SLUG.get(room_slug)
        if room and guests and guests > room["guests"]:
            self.add_error("guests", f"{room['name']} accommodates up to {room['guests']} guests.")
        return cleaned


class GuestDetailsForm(forms.Form):
    name = forms.CharField(max_length=120)
    email = forms.EmailField()
    phone = forms.CharField(max_length=40, required=False)
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 4}))


class ContactForm(forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ["name", "email", "subject", "message"]
        widgets = {"message": forms.Textarea(attrs={"rows": 6})}


def styled_fields(form):
    for field in form.fields.values():
        field.widget.attrs.setdefault("class", "field-input")
