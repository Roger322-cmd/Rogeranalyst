from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required

from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.utils import timezone

from .forms import UserRegisterForm, UserUpdateForm, ProfileUpdateForm
from .forms_otp import PasswordResetOTPRequestForm, PasswordResetOTPVerifyForm
from .models import PasswordResetOTP
from .otp_utils import generate_otp_code


def register(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                'Your account has been created! You are now able to log in',
            )
            return redirect('login')
    else:
        form = UserRegisterForm()
    return render(request, 'users/register.html', {'form': form})


@login_required
def profile(request):
    if request.method == 'POST':
        # Some users may not have a Profile yet; create on-demand.
        if not hasattr(request.user, 'profile'):
            request.user.profile = None
            from .models import Profile
            Profile.objects.create(user=request.user)

        u_form = UserUpdateForm(request.POST, instance=request.user)
        p_form = ProfileUpdateForm(
            request.POST, request.FILES, instance=request.user.profile
        )

        if u_form.is_valid() and p_form.is_valid():
            u_form.save()
            p_form.save()
            messages.success(request, 'Your account has been Updated!')
            return redirect('profile')
    else:
        u_form = UserUpdateForm(instance=request.user)
        p_form = ProfileUpdateForm(instance=request.user.profile)

    context = {'u_form': u_form, 'p_form': p_form}
    return render(request, 'users/profile.html', context)


def password_reset_otp_request(request):
    """Step 1: accept email, send a 6-digit OTP."""
    if request.method == 'POST':
        form = PasswordResetOTPRequestForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            otp_code = generate_otp_code(length=6)

            try:
                user = User.objects.get(email=email)
            except User.DoesNotExist:
                # Don’t reveal whether the email exists.
                return render(request, 'users/password_reset_otp_sent.html')

            # Create OTP (invalidate previous unused OTPs)
            PasswordResetOTP.objects.filter(user=user, used=False).update(used=True)
            PasswordResetOTP.objects.create(user=user, code=otp_code)

            send_mail(
                subject='Your OTP code for password reset',
                message=(
                    f'Your password reset code is: {otp_code}\n\n'
                    f'It expires in 10 minutes.'
                ),
                from_email=None,
                recipient_list=[email],
                fail_silently=True,
            )

            return render(request, 'users/password_reset_otp_sent.html')
    else:
        form = PasswordResetOTPRequestForm()

    return render(request, 'users/password_reset_otp_request.html', {'form': form})


def password_reset_otp_verify(request):
    """Step 2: verify OTP, set a new password."""
    if request.method != 'POST':
        form = PasswordResetOTPVerifyForm()
        return render(
            request,
            'users/password_reset_otp_verify.html',
            {'form': form},
        )

    form = PasswordResetOTPVerifyForm(request.POST)
    if not form.is_valid():
        return render(
            request,
            'users/password_reset_otp_verify.html',
            {'form': form},
        )

    otp_code = form.cleaned_data['otp_code'].strip()

    # Find latest matching unused OTP
    otp = (
        PasswordResetOTP.objects.filter(code=otp_code, used=False)
        .order_by('-created_at')
        .first()
    )

    if not otp:
        form.add_error('otp_code', 'Invalid OTP code.')
        return render(
            request,
            'users/password_reset_otp_verify.html',
            {'form': form},
        )

    # TTL: 10 minutes
    ttl_seconds = 10 * 60
    if otp.is_expired(ttl_seconds=ttl_seconds):
        otp.used = True
        otp.save(update_fields=['used'])
        form.add_error('otp_code', 'OTP expired. Please request a new one.')
        return render(
            request,
            'users/password_reset_otp_verify.html',
            {'form': form},
        )

    user = otp.user
    new_password = form.cleaned_data['new_password1']

    user.set_password(new_password)
    user.save(update_fields=['password'])

    otp.used = True
    otp.save(update_fields=['used'])

    messages.success(request, 'Your password has been reset successfully.')
    return render(request, 'users/password_reset_otp_complete.html')


