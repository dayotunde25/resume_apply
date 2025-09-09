from flask import Blueprint, request, jsonify, current_app
from flask_login import login_required, current_user
from app.models import JobApplication, Payment
import requests
from datetime import datetime

api = Blueprint('api', __name__)

@api.route('/job-applications/<job_id>/status', methods=['PUT'])
@login_required
def update_job_status(job_id):
    data = request.get_json()
    new_status = data.get('status')

    if new_status not in ['applied', 'interviewing', 'rejected', 'hired']:
        return jsonify({'error': 'Invalid status'}), 400

    result = current_app.db.job_applications.update_one(
        {'_id': job_id, 'user_id': current_user.id},
        {'$set': {'status': new_status, 'updated_at': datetime.utcnow()}}
    )

    if result.modified_count == 0:
        return jsonify({'error': 'Job application not found'}), 404

    return jsonify({'success': True})

@api.route('/job-applications/<job_id>', methods=['DELETE'])
@login_required
def delete_job_application(job_id):
    result = current_app.db.job_applications.delete_one({
        '_id': job_id,
        'user_id': current_user.id
    })

    if result.deleted_count == 0:
        return jsonify({'error': 'Job application not found'}), 404

    return jsonify({'success': True})

@api.route('/resumes/<resume_id>/optimize', methods=['POST'])
@login_required
def optimize_resume(resume_id):
    # Get resume data
    resume_data = current_app.db.resumes.find_one({
        '_id': resume_id,
        'user_id': current_user.id
    })

    if not resume_data:
        return jsonify({'error': 'Resume not found'}), 404

    # Generate ATS-optimized version
    optimized_content = generate_ats_optimized_resume(resume_data['parsed_data'])

    # Update resume
    current_app.db.resumes.update_one(
        {'_id': resume_id},
        {'$set': {'ats_optimized': optimized_content, 'updated_at': datetime.utcnow()}}
    )

    return jsonify({'success': True, 'optimized_content': optimized_content})

@api.route('/cover-letter/generate', methods=['POST'])
@login_required
def generate_cover_letter_api():
    data = request.get_json()
    job_description = data.get('job_description')
    resume_id = data.get('resume_id')

    if not job_description:
        return jsonify({'error': 'Job description is required'}), 400

    # Get resume data if provided
    resume_data = None
    if resume_id:
        resume = current_app.db.resumes.find_one({
            '_id': resume_id,
            'user_id': current_user.id
        })
        if resume:
            resume_data = resume['parsed_data']

    # Generate cover letter using AI
    cover_letter = generate_ai_cover_letter(job_description, resume_data)

    return jsonify({'cover_letter': cover_letter})

@api.route('/payments/paystack/initialize', methods=['POST'])
@login_required
def initialize_paystack_payment():
    data = request.get_json()
    amount = data.get('amount')  # Amount in kobo (₦)
    plan = data.get('plan', 'monthly')

    if not amount:
        return jsonify({'error': 'Amount is required'}), 400

    # Initialize Paystack payment
    headers = {
        'Authorization': f'Bearer {current_app.config["PAYSTACK_SECRET_KEY"]}',
        'Content-Type': 'application/json'
    }

    payload = {
        'email': current_user.email,
        'amount': amount,
        'callback_url': f"{request.host_url}payment/callback",
        'metadata': {
            'user_id': current_user.id,
            'plan': plan
        }
    }

    response = requests.post(
        'https://api.paystack.co/transaction/initialize',
        json=payload,
        headers=headers
    )

    if response.status_code == 200:
        data = response.json()
        return jsonify({
            'authorization_url': data['data']['authorization_url'],
            'reference': data['data']['reference']
        })
    else:
        return jsonify({'error': 'Payment initialization failed'}), 500

@api.route('/payments/flutterwave/initialize', methods=['POST'])
@login_required
def initialize_flutterwave_payment():
    data = request.get_json()
    amount = data.get('amount')  # Amount in NGN
    plan = data.get('plan', 'monthly')

    if not amount:
        return jsonify({'error': 'Amount is required'}), 400

    # Initialize Flutterwave payment
    headers = {
        'Authorization': f'Bearer {current_app.config["FLUTTERWAVE_SECRET_KEY"]}',
        'Content-Type': 'application/json'
    }

    payload = {
        'tx_ref': f"resume-app-{current_user.id}-{datetime.utcnow().timestamp()}",
        'amount': amount,
        'currency': 'NGN',
        'redirect_url': f"{request.host_url}payment/callback",
        'customer': {
            'email': current_user.email,
            'name': current_user.name
        },
        'customizations': {
            'title': 'Resume App Premium Subscription',
            'description': f'{plan.capitalize()} subscription'
        }
    }

    response = requests.post(
        'https://api.flutterwave.com/v3/payments',
        json=payload,
        headers=headers
    )

    if response.status_code == 200:
        data = response.json()
        return jsonify({
            'link': data['data']['link']
        })
    else:
        return jsonify({'error': 'Payment initialization failed'}), 500

@api.route('/analytics')
@login_required
def get_analytics():
    # Get user's job application stats
    jobs = list(current_app.db.job_applications.find({'user_id': current_user.id}))

    total_applications = len(jobs)
    status_counts = {}
    monthly_applications = {}

    for job in jobs:
        status = job.get('status', 'applied')
        status_counts[status] = status_counts.get(status, 0) + 1

        # Monthly breakdown
        month = job.get('application_date', datetime.utcnow()).strftime('%Y-%m')
        monthly_applications[month] = monthly_applications.get(month, 0) + 1

    return jsonify({
        'total_applications': total_applications,
        'status_counts': status_counts,
        'monthly_applications': monthly_applications
    })

def generate_ats_optimized_resume(parsed_data):
    """
    Generate ATS-optimized version of resume content
    """
    try:
        # Try different AI services in order of preference
        if current_app.config.get('GEMINI_API_KEY'):
            return optimize_resume_with_gemini(parsed_data)
        elif current_app.config.get('OPENROUTER_API_KEY'):
            return optimize_resume_with_openrouter(parsed_data)
        elif current_app.config.get('GROQ_API_KEY'):
            return optimize_resume_with_groq(parsed_data)
        else:
            # Fallback to basic optimization
            return optimize_resume_basic(parsed_data)
    except Exception as e:
        print(f"ATS optimization failed: {e}")
        return optimize_resume_basic(parsed_data)


def optimize_resume_with_gemini(parsed_data):
    """Optimize resume using Google Gemini AI"""
    try:
        import google.generativeai as genai

        genai.configure(api_key=current_app.config['GEMINI_API_KEY'])
        model = genai.GenerativeModel('gemini-pro')

        prompt = f"""
        Optimize the following resume for ATS (Applicant Tracking Systems):

        Original Resume Data:
        {parsed_data}

        Please provide an ATS-optimized version that:
        1. Uses relevant keywords from the experience and skills
        2. Includes quantifiable achievements
        3. Uses standard section headings
        4. Maintains professional formatting
        5. Is concise and impactful

        Return the optimized resume content as plain text.
        """

        response = model.generate_content(prompt)
        return response.text.strip()

    except Exception as e:
        print(f"Gemini ATS optimization failed: {e}")
        raise


def optimize_resume_with_openrouter(parsed_data):
    """Optimize resume using OpenRouter API"""
    try:
        import requests

        headers = {
            'Authorization': f"Bearer {current_app.config['OPENROUTER_API_KEY']}",
            'Content-Type': 'application/json'
        }

        data = {
            "model": "anthropic/claude-3-haiku",
            "messages": [{
                "role": "user",
                "content": f"Optimize this resume for ATS systems: {parsed_data}"
            }]
        }

        response = requests.post('https://openrouter.ai/api/v1/chat/completions', json=data, headers=headers)
        result = response.json()

        return result['choices'][0]['message']['content']

    except Exception as e:
        print(f"OpenRouter ATS optimization failed: {e}")
        raise


def optimize_resume_with_groq(parsed_data):
    """Optimize resume using Groq API"""
    try:
        from groq import Groq

        client = Groq(api_key=current_app.config['GROQ_API_KEY'])

        chat_completion = client.chat.completions.create(
            messages=[{
                "role": "user",
                "content": f"Optimize this resume for ATS systems: {parsed_data}"
            }],
            model="llama3-8b-8192",
        )

        return chat_completion.choices[0].message.content

    except Exception as e:
        print(f"Groq ATS optimization failed: {e}")
        raise


def optimize_resume_basic(parsed_data):
    """Basic ATS optimization as fallback"""
    # Simple keyword optimization and formatting
    if isinstance(parsed_data, dict):
        name = parsed_data.get('name', 'Unknown')
        skills = parsed_data.get('skills', [])
        experience = parsed_data.get('experience', [])

        optimized = f"""
{name}

PROFESSIONAL SUMMARY
Results-driven professional with experience in {', '.join(skills[:5]) if skills else 'various fields'}.

SKILLS
{', '.join(skills) if skills else 'Various technical and soft skills'}

PROFESSIONAL EXPERIENCE
"""

        for exp in experience[:3]:  # Limit to 3 most recent
            if isinstance(exp, dict):
                optimized += f"""
{exp.get('job_title', 'Position')} at {exp.get('company', 'Company')}
{exp.get('duration', 'Duration')}
{exp.get('description', 'Key responsibilities and achievements')}
"""

        return optimized.strip()

    return str(parsed_data)


def generate_ai_cover_letter(job_description, resume_data=None):
    """
    Generate AI-powered cover letter
    """
    try:
        # Try different AI services in order of preference
        if current_app.config.get('GEMINI_API_KEY'):
            return generate_cover_letter_with_gemini(job_description, resume_data)
        elif current_app.config.get('OPENROUTER_API_KEY'):
            return generate_cover_letter_with_openrouter(job_description, resume_data)
        elif current_app.config.get('GROQ_API_KEY'):
            return generate_cover_letter_with_groq(job_description, resume_data)
        else:
            # Fallback to basic template
            return generate_basic_cover_letter(job_description, resume_data)
    except Exception as e:
        print(f"AI cover letter generation failed: {e}")
        return generate_basic_cover_letter(job_description, resume_data)


def generate_cover_letter_with_gemini(job_description, resume_data=None):
    """Generate cover letter using Google Gemini AI"""
    try:
        import google.generativeai as genai

        genai.configure(api_key=current_app.config['GEMINI_API_KEY'])
        model = genai.GenerativeModel('gemini-pro')

        resume_text = ""
        if resume_data:
            resume_text = f"Resume: {resume_data}"

        prompt = f"Write a professional cover letter for this job: {job_description}. {resume_text}"
        response = model.generate_content(prompt)
        return response.text.strip()

    except Exception as e:
        print(f"Gemini cover letter generation failed: {e}")
        raise


def generate_cover_letter_with_openrouter(job_description, resume_data=None):
    """Generate cover letter using OpenRouter API"""
    try:
        import requests

        resume_text = ""
        if resume_data:
            resume_text = f"Resume: {resume_data}"

        headers = {
            'Authorization': f"Bearer {current_app.config['OPENROUTER_API_KEY']}",
            'Content-Type': 'application/json'
        }

        data = {
            "model": "anthropic/claude-3-haiku",
            "messages": [{
                "role": "user",
                "content": f"Write a professional cover letter for this job: {job_description}. {resume_text}"
            }]
        }

        response = requests.post('https://openrouter.ai/api/v1/chat/completions', json=data, headers=headers)
        result = response.json()

        return result['choices'][0]['message']['content']

    except Exception as e:
        print(f"OpenRouter cover letter generation failed: {e}")
        raise


def generate_cover_letter_with_groq(job_description, resume_data=None):
    """Generate cover letter using Groq API"""
    try:
        from groq import Groq

        resume_text = ""
        if resume_data:
            resume_text = f"Resume: {resume_data}"

        client = Groq(api_key=current_app.config['GROQ_API_KEY'])

        chat_completion = client.chat.completions.create(
            messages=[{
                "role": "user",
                "content": f"Write a professional cover letter for this job: {job_description}. {resume_text}"
            }],
            model="llama3-8b-8192",
        )

        return chat_completion.choices[0].message.content

    except Exception as e:
        print(f"Groq cover letter generation failed: {e}")
        raise


def generate_basic_cover_letter(job_description, resume_data=None):
    """Generate a basic cover letter template"""
    return f"""
Dear Hiring Manager,

I am writing to express my strong interest in the position described in your job posting. With my background and skills, I am confident I would be a valuable addition to your team.

The job description highlights several requirements that align perfectly with my experience and qualifications. I am particularly excited about the opportunity to contribute to your organization's goals and grow professionally in this role.

I would welcome the opportunity to discuss how my background, skills, and enthusiasm can contribute to your team's success. Thank you for considering my application.

Best regards,
[Your Name]
"""