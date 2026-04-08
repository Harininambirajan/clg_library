from django.contrib import admin
from .models import Student, Book, Reservation, WaitingList

# This makes the "Books" link appear
@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ('title', 'book_code', 'available_copies', 'total_copies')
    search_fields = ('title', 'book_code')

# This makes the "Reservations" link appear (to track 2-day due dates)
@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ('student', 'book', 'issue_date', 'due_date', 'is_returned', 'fine_paid')
    list_filter = ('is_returned', 'fine_paid')

# This makes the "Waiting List" link appear
admin.site.register(WaitingList)

# You already have Student, but let's make it look better
@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('register_number', 'email', 'user_type', 'membership')