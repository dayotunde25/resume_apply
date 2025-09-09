from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import jwt

class User(UserMixin):
    def __init__(self, user_data):
        self.id = str(user_data.get('_id'))
        self.email = user_data.get('email')
        self.name = user_data.get('name')
        self.subscription_type = user_data.get('subscription_type', 'free')
        self.subscription_end = user_data.get('subscription_end')
        self.cv_count = user_data.get('cv_count', 0)
        self.cover_letter_count = user_data.get('cover_letter_count', 0)
        self.created_at = user_data.get('created_at')
        self.referral_code = user_data.get('referral_code')
        self.referred_by = user_data.get('referred_by')

    @staticmethod
    def get_by_id(user_id):
        from flask import current_app
        user_data = current_app.db.users.find_one({'_id': user_id})
        return User(user_data) if user_data else None

    @staticmethod
    def get_by_email(email):
        from flask import current_app
        user_data = current_app.db.users.find_one({'email': email})
        return User(user_data) if user_data else None

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def get_reset_token(self, expires_sec=1800):
        from flask import current_app
        payload = {
            'user_id': self.id,
            'exp': datetime.utcnow() + timedelta(seconds=expires_sec)
        }
        return jwt.encode(payload, current_app.config['SECRET_KEY'], algorithm='HS256')

    @staticmethod
    def verify_reset_token(token):
        from flask import current_app
        try:
            payload = jwt.decode(token, current_app.config['SECRET_KEY'], algorithms=['HS256'])
            user_id = payload['user_id']
        except:
            return None
        return User.get_by_id(user_id)

    def is_premium(self):
        if self.subscription_type == 'premium':
            if self.subscription_end and self.subscription_end > datetime.utcnow():
                return True
        return False

    def can_create_cv(self):
        from flask import current_app
        if self.is_premium():
            return True
        return self.cv_count < current_app.config['FREE_CV_LIMIT']

    def can_create_cover_letter(self):
        from flask import current_app
        if self.is_premium():
            return True
        return self.cover_letter_count < current_app.config['FREE_COVER_LETTER_LIMIT']

class Resume:
    def __init__(self, resume_data):
        self.id = str(resume_data.get('_id'))
        self.user_id = resume_data.get('user_id')
        self.original_filename = resume_data.get('original_filename')
        self.parsed_data = resume_data.get('parsed_data')
        self.ats_optimized = resume_data.get('ats_optimized')
        self.created_at = resume_data.get('created_at')
        self.updated_at = resume_data.get('updated_at')

    @staticmethod
    def get_by_user(user_id):
        from flask import current_app
        resumes = current_app.db.resumes.find({'user_id': user_id})
        return [Resume(resume) for resume in resumes]

class JobApplication:
    def __init__(self, job_data):
        self.id = str(job_data.get('_id'))
        self.user_id = job_data.get('user_id')
        self.company_name = job_data.get('company_name')
        self.job_title = job_data.get('job_title')
        self.application_date = job_data.get('application_date')
        self.status = job_data.get('status', 'applied')
        self.follow_up_date = job_data.get('follow_up_date')
        self.notes = job_data.get('notes')
        self.resume_used = job_data.get('resume_used')
        self.cover_letter_used = job_data.get('cover_letter_used')

    @staticmethod
    def get_by_user(user_id):
        from flask import current_app
        jobs = current_app.db.job_applications.find({'user_id': user_id})
        return [JobApplication(job) for job in jobs]

class Payment:
    def __init__(self, payment_data):
        self.id = str(payment_data.get('_id'))
        self.user_id = payment_data.get('user_id')
        self.amount = payment_data.get('amount')
        self.currency = payment_data.get('currency')
        self.gateway = payment_data.get('gateway')  # paystack, flutterwave, stripe
        self.transaction_id = payment_data.get('transaction_id')
        self.status = payment_data.get('status')
        self.created_at = payment_data.get('created_at')

class Referral:
    def __init__(self, referral_data):
        self.id = str(referral_data.get('_id'))
        self.referrer_id = referral_data.get('referrer_id')
        self.referred_email = referral_data.get('referred_email')
        self.status = referral_data.get('status', 'pending')  # pending, registered, rewarded
        self.created_at = referral_data.get('created_at')
        self.rewarded_at = referral_data.get('rewarded_at')

    @staticmethod
    def get_referrals_by_user(user_id):
        from flask import current_app
        referrals = current_app.db.referrals.find({'referrer_id': user_id})
        return [Referral(ref) for ref in referrals]

    @staticmethod
    def count_successful_referrals(user_id):
        from flask import current_app
        return current_app.db.referrals.count_documents({
            'referrer_id': user_id,
            'status': 'rewarded'
        })