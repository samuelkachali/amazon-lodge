from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("rooms/", views.rooms, name="rooms"),
    path("rooms/<slug:slug>/", views.room_detail, name="room_detail"),
    path("experiences/", views.information_page, {"page_key": "experiences"}, name="experiences"),
    path("dining/", views.information_page, {"page_key": "dining"}, name="dining"),
    path("about/", views.information_page, {"page_key": "about"}, name="about"),
    path("location/", views.information_page, {"page_key": "location"}, name="location"),
    path("contact/", views.contact, name="contact"),
    path("reserve/dates/", views.reservation_dates, name="reservation_dates"),
    path("reserve/details/", views.reservation_details, name="reservation_details"),
    path("reserve/review/", views.reservation_review, name="reservation_review"),
    path("reserve/confirmation/<int:reservation_id>/", views.reservation_confirmation, name="reservation_confirmation"),
]
