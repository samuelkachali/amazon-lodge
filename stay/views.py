import secrets
from datetime import date
from django.contrib import messages
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from .catalog import PAGES, ROOMS
from .forms import ContactForm, GuestDetailsForm, ReservationDatesForm, ROOMS_BY_SLUG, styled_fields
from .models import ReservationRequest


def base_context(request, **extra):
    return {"current_path": request.path, **extra}


def home(request):
    availability_form = ReservationDatesForm(initial={"check_in": "", "check_out": "", "room": "canopy-room", "guests": 2})
    styled_fields(availability_form)
    return render(request, "stay/home.html", base_context(request, rooms=ROOMS, availability_form=availability_form))


def rooms(request):
    filtered = ROOMS
    price = request.GET.get("price", "")
    bed = request.GET.get("bed", "")
    view = request.GET.get("view", "")
    guests = request.GET.get("guests", "")
    if price == "under-100000":
        filtered = [r for r in filtered if r["price"] < 100000]
    elif price == "under-150000":
        filtered = [r for r in filtered if r["price"] < 150000]
    if bed:
        filtered = [r for r in filtered if r["bed"] == bed]
    if view:
        filtered = [r for r in filtered if r["view"] == view]
    if guests:
        try:
            count = int(guests)
            filtered = [r for r in filtered if r["guests"] >= count]
        except ValueError:
            guests = ""
    return render(request, "stay/rooms.html", base_context(
        request, rooms=filtered, filters={"price": price, "bed": bed, "view": view, "guests": guests},
    ))


def room_detail(request, slug):
    room = next((item for item in ROOMS if item["slug"] == slug), None)
    if not room:
        raise Http404
    return render(request, "stay/room_detail.html", base_context(request, room=room))


def information_page(request, page_key):
    return render(request, "stay/information.html", base_context(request, page=PAGES[page_key], page_key=page_key))


def contact(request):
    form = ContactForm(request.POST or None)
    styled_fields(form)
    if request.method == "POST" and form.is_valid():
        form.save()
        return render(request, "stay/contact.html", base_context(request, sent=True, form=ContactForm()))
    return render(request, "stay/contact.html", base_context(request, sent=False, form=form))


def reservation_dates(request):
    initial = {}
    for field in ("check_in", "check_out", "room", "guests"):
        if request.GET.get(field):
            initial[field] = request.GET[field]
    initial.setdefault("room", "canopy-room")
    initial.setdefault("guests", 2)
    form = ReservationDatesForm(request.POST or None, initial=initial)
    styled_fields(form)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        request.session["reservation"] = {
            "check_in": data["check_in"].isoformat(),
            "check_out": data["check_out"].isoformat(),
            "room": data["room"],
            "guests": data["guests"],
        }
        return redirect("reservation_details")
    return render(request, "stay/reservation_dates.html", base_context(request, form=form, step=1))


def reservation_details(request):
    selection = request.session.get("reservation")
    if not selection:
        return redirect("reservation_dates")
    form = GuestDetailsForm(request.POST or None, initial=request.session.get("guest_details", {}))
    styled_fields(form)
    if request.method == "POST" and form.is_valid():
        request.session["guest_details"] = form.cleaned_data
        return redirect("reservation_review")
    return render(request, "stay/reservation_details.html", base_context(request, form=form, selection=selection, room=ROOMS_BY_SLUG[selection["room"]], step=2))


def reservation_review(request):
    selection = request.session.get("reservation")
    details = request.session.get("guest_details")
    if not selection or not details:
        return redirect("reservation_dates")
    room = ROOMS_BY_SLUG[selection["room"]]
    check_in, check_out = date.fromisoformat(selection["check_in"]), date.fromisoformat(selection["check_out"])
    nights = (check_out - check_in).days
    if request.method == "POST":
        reservation = ReservationRequest.objects.create(
            room_slug=room["slug"], room_name=room["name"], check_in=check_in, check_out=check_out,
            guests=selection["guests"], reference=secrets.token_hex(4).upper(),
            **details,
        )
        request.session["reservation_confirmation"] = reservation.reference
        request.session.pop("reservation", None)
        request.session.pop("guest_details", None)
        return redirect("reservation_confirmation", reservation_id=reservation.pk)
    return render(request, "stay/reservation_review.html", base_context(
        request, room=room, selection=selection, details=details, check_in=check_in, check_out=check_out,
        nights=nights, step=3,
    ))


def reservation_confirmation(request, reservation_id):
    reservation = get_object_or_404(ReservationRequest, pk=reservation_id)
    if request.session.get("reservation_confirmation") != reservation.reference:
        raise Http404
    return render(request, "stay/reservation_confirmation.html", base_context(request, reservation=reservation, step=4))
