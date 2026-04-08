import random
from django.shortcuts import render, redirect, get_object_or_404
from django.core.mail import send_mail
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages
from .models import Student, Book, Reservation, WaitingList
from django.contrib.auth import authenticate, login, logout
from django.utils import timezone
from datetime import timedelta
from django.db import models 
from django.contrib.auth.decorators import login_required
from django.db.models import Q

otp_storage = {}

def home(request):
    # Fetch all books from the database so the 'books' variable exists
    books = Book.objects.all() 
    return render(request, 'home.html', {'books': books})

def login_page(request):
    # If a user is already logged in, don't show the login page, send them to dashboard
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'aadhi.html')

def login_user(request):
    if request.method == "POST":
        u = request.POST.get('username')
        p = request.POST.get('password')
        
        user = authenticate(request, username=u, password=p)
        
        if user is not None:
            login(request, user) # Starts the session
            # If there is a ?next=/dashboard/ in the URL, go there, otherwise go to dashboard
            next_url = request.GET.get('next', 'dashboard')
            return redirect(next_url) 
        else:
            messages.error(request, "Invalid username or password")
            return redirect('login_page') 

def logout_user(request):
    logout(request) # Use Django's built-in logout to clear session properly
    return redirect('login_page')

@login_required
def dashboard(request):
    try:
        # Link the logged-in User to the Student model via email
        student = Student.objects.get(email=request.user.email)
        res_list = Reservation.objects.filter(student=student, is_returned=False)
        waiting_list = WaitingList.objects.filter(student=student)
        all_books = Book.objects.all() 
        
        context = {
            'student': student,
            'reservations': res_list,
            'waiting_list': waiting_list,
            'all_books': all_books,
            # Added () to call the function and calculate the sum correctly
            'total_fine': sum(r.calculate_fine() for r in res_list),
            'count': res_list.count(),
            'limit': student.get_book_limit(),
        }
    except Student.DoesNotExist:
        # Fallback if the user is logged in but no Student profile exists
        context = {'student': {'register_number': 'Guest', 'membership': 'regular'}}

    return render(request, 'dashboard.html', context)

@csrf_exempt
def send_otp_view(request):
    if request.method == "POST":
        try:
            email = request.POST.get('email')
            username = request.POST.get('username')
            user_type = request.POST.get('user_type')
            
            if not email or not username:
                return JsonResponse({'status': 'error', 'message': 'Email and Username are required'})
            
            if Student.objects.filter(register_number=username).exists():
                return JsonResponse({'status': 'error', 'message': 'This Username is already registered.'})
            
            otp = str(random.randint(100000, 999999))
            otp_storage[email] = {'otp': otp, 'username': username, 'user_type': user_type}
            
            # Note: Ensure libraryadministrative@gmail.com matches your settings.py EMAIL_HOST_USER
            send_mail(
                "BiblioSphere - Your OTP", 
                f"Hello {username}, your verification code is: {otp}", 
                'libraryadministrative@gmail.com', 
                [email], 
                fail_silently=False
            )
            return JsonResponse({'status': 'success'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Invalid Method'})

@csrf_exempt
def verify_otp_view(request):
    if request.method == "POST":
        email = request.POST.get('email')
        user_provided_otp = request.POST.get('otp')
        password = request.POST.get('password')
        stored_data = otp_storage.get(email)
        
        if stored_data and stored_data['otp'] == user_provided_otp:
            try:
                if not Student.objects.filter(register_number=stored_data['username']).exists():
                    # Create the Student record
                    Student.objects.create(
                        email=email, 
                        register_number=stored_data['username'], 
                        password=password, 
                        user_type=stored_data['user_type'], 
                        is_verified=True
                    )
                    del otp_storage[email]
                    return JsonResponse({'status': 'success', 'message': 'Account created!'})
                else:
                    return JsonResponse({'status': 'error', 'message': 'Username already exists.'})
            except Exception as e:
                return JsonResponse({'status': 'error', 'message': f'Database Error: {str(e)}'})
        else:
            return JsonResponse({'status': 'error', 'message': 'Invalid or expired OTP.'})
    return JsonResponse({'status': 'error', 'message': 'Invalid request method.'})

def apply_premium(request):
    reg_num = request.session.get('user_reg_num') 
    if reg_num:
        student = Student.objects.get(register_number=reg_num)
        student.premium_requested = True
        student.save()
        messages.success(request, "Request sent to Admin!")
    return redirect('dashboard')

def admin_dashboard(request):
    requests = Student.objects.filter(premium_requested=True, membership='regular')
    return render(request, 'admin_dashboard.html', {'requests': requests})

def approve_premium(request, student_id):
    student = Student.objects.get(id=student_id)
    student.membership = 'premium'
    student.premium_requested = False
    student.save()
    return redirect('admin_dashboard')

@login_required
def reserve_book_action(request, book_id):
    if request.method == "POST":
        student = Student.objects.get(email=request.user.email)
        book = get_object_or_404(Book, id=book_id)
        current_count = Reservation.objects.filter(student=student, is_returned=False).count()
        
        if current_count < student.get_book_limit() and book.available_copies > 0:
            Reservation.objects.create(student=student, book=book)
            book.available_copies -= 1
            book.save()
            messages.success(request, f"Successfully reserved {book.title}")
        else:
            messages.error(request, "Cannot reserve: Limit reached or out of stock.")
            
    return redirect('/dashboard/?tab=search')

@login_required
def extend_due_date(request, res_id):
    if request.method == "POST":
        res = get_object_or_404(Reservation, id=res_id)
        student = res.student
        
        # Extension logic (2 for students, unlimited for teachers)
        limit = 999 if student.user_type == 'teacher' else 2
        
        if res.extension_count < limit:
            res.due_date += timedelta(days=15)
            res.extension_count += 1
            res.save()
            messages.success(request, f"Extended {res.book.title} by 15 days!")
        else:
            messages.error(request, "Maximum extension limit reached for this book!")
            
    return redirect('/dashboard/?tab=extension')