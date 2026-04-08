from django.contrib import admin
from django.urls import path
from library import views  # Ensure this points to your app folder

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),
    path('login/', views.login_page, name='login_page'),
    path('login-user/', views.login_user, name='login_user'),
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # These names are what aadhi.html is looking for
    path('send-otp/', views.send_otp_view, name='send_otp_view'),
    path('verify-otp/', views.verify_otp_view, name='verify_otp_view'),
    path('logout/', views.logout_user, name='logout_user'),
    path('reserve/<int:book_id>/', views.reserve_book_action, name='reserve_book_action'),
    path('extend/<int:res_id>/', views.extend_due_date, name='extend_due_date'),
]