from flask import Blueprint, render_template, redirect, url_for, flash, request, session, current_app
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash
from app.models import User
import re
from datetime import datetime
import uuid

auth = Blueprint('auth', __name__)

@auth.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))

    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        user = User.get_by_email(email)
        if user and user.check_password(password):
            login_user(user)
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('main.dashboard'))
        else:
            flash('Invalid email or password', 'error')

    return render_template('auth/login.html')

@auth.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))

    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        referral_code = request.form.get('referral_code')

        # Validation
        if not all([name, email, password, confirm_password]):
            flash('All fields are required', 'error')
            return render_template('auth/register.html')

        if password != confirm_password:
            flash('Passwords do not match', 'error')
            return render_template('auth/register.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters long', 'error')
            return render_template('auth/register.html')

        if not re.match(r'^[^@]+@[^@]+\.[^@]+$', email):
            flash('Invalid email format', 'error')
            return render_template('auth/register.html')

        if User.get_by_email(email):
            flash('Email already registered', 'error')
            return render_template('auth/register.html')

        # Check referral code
        referred_by = None
        if referral_code:
            referrer = current_app.db.users.find_one({'referral_code': referral_code})
            if referrer:
                referred_by = str(referrer['_id'])

        # Create user
        user_data = {
            'name': name,
            'email': email,
            'password_hash': generate_password_hash(password),
            'subscription_type': 'free',
            'cv_count': 0,
            'cover_letter_count': 0,
            'referral_code': str(uuid.uuid4())[:8].upper(),
            'referred_by': referred_by,
            'created_at': datetime.utcnow()
        }

        result = current_app.db.users.insert_one(user_data)
        user = User.get_by_id(str(result.inserted_id))

        # Create referral record if referred
        if referred_by:
            current_app.db.referrals.insert_one({
                'referrer_id': referred_by,
                'referred_email': email,
                'status': 'registered',
                'created_at': datetime.utcnow()
            })

        login_user(user)
        flash('Account created successfully!', 'success')
        return redirect(url_for('main.dashboard'))

    return render_template('auth/register.html')

@auth.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('main.index'))

@auth.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    if request.method == 'POST':
        email = request.form.get('email')
        user = User.get_by_email(email)
        if user:
            token = user.get_reset_token()
            # Send email with reset link
            flash('Password reset link sent to your email', 'info')
        else:
            flash('Email not found', 'error')
    return render_template('auth/reset_password.html')

@auth.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password_token(token):
    user = User.verify_reset_token(token)
    if not user:
        flash('Invalid or expired token', 'error')
        return redirect(url_for('auth.reset_password'))

    if request.method == 'POST':
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')

        if password != confirm_password:
            flash('Passwords do not match', 'error')
            return render_template('auth/reset_password_token.html', token=token)

        user.set_password(password)
        current_app.db.users.update_one(
            {'_id': user.id},
            {'$set': {'password_hash': user.password_hash}}
        )
        flash('Password updated successfully', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/reset_password_token.html', token=token)