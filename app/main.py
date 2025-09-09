from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, send_file, current_app
from flask_login import login_required, current_user
from app.models import Resume, JobApplication, Referral
from werkzeug.utils import secure_filename
import os
from datetime import datetime, timedelta
import json

main = Blueprint('main', __name__)

@main.route('/')
def index():
    return render_template('index.html')

@main.route('/dashboard')
@login_required
def dashboard():
    # Get user's data
    resumes = Resume.get_by_user(current_user.id)
    jobs = JobApplication.get_by_user(current_user.id)
    referrals = Referral.get_referrals_by_user(current_user.id)
    successful_referrals = Referral.count_successful_referrals(current_user.id)

    # Calculate stats
    total_applications = len(jobs)
    pending_applications = len([j for j in jobs if j.status in ['applied', 'interviewing']])
    successful_applications = len([j for j in jobs if j.status == 'hired'])

    return render_template('dashboard.html',
                         resumes=resumes,
                         jobs=jobs,
                         referrals=referrals,
                         successful_referrals=successful_referrals,
                         total_applications=total_applications,
                         pending_applications=pending_applications,
                         successful_applications=successful_applications)

@main.route('/upload-cv', methods=['GET', 'POST'])
@login_required
def upload_cv():
    if not current_user.can_create_cv():
        flash('You have reached your free CV limit. Upgrade to premium for unlimited CVs.', 'warning')
        return redirect(url_for('main.pricing'))

    if request.method == 'POST':
        if 'cv_file' not in request.files:
            flash('No file selected', 'error')
            return redirect(request.url)

        file = request.files['cv_file']
        if file.filename == '':
            flash('No file selected', 'error')
            return redirect(request.url)

        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
            file.save(file_path)

            # Parse CV
            parsed_data = parse_cv(file_path)

            # Save to database
            resume_data = {
                'user_id': current_user.id,
                'original_filename': filename,
                'parsed_data': parsed_data,
                'created_at': datetime.utcnow(),
                'updated_at': datetime.utcnow()
            }

            current_app.db.resumes.insert_one(resume_data)

            # Update user CV count
            current_app.db.users.update_one(
                {'_id': current_user.id},
                {'$inc': {'cv_count': 1}}
            )

            flash('CV uploaded and parsed successfully!', 'success')
            return redirect(url_for('main.dashboard'))

    return render_template('upload_cv.html')

@main.route('/generate-cover-letter', methods=['GET', 'POST'])
@login_required
def generate_cover_letter():
    if not current_user.can_create_cover_letter():
        flash('You have reached your free cover letter limit. Upgrade to premium for unlimited cover letters.', 'warning')
        return redirect(url_for('main.pricing'))

    if request.method == 'POST':
        job_description = request.form.get('job_description')
        resume_id = request.form.get('resume_id')

        if not job_description:
            flash('Please provide a job description', 'error')
            return redirect(request.url)

        # Get resume data
        resume = None
        if resume_id:
            resume_data = current_app.db.resumes.find_one({'_id': resume_id, 'user_id': current_user.id})
            if resume_data:
                resume = Resume(resume_data)

        # Generate cover letter
        cover_letter = generate_ai_cover_letter(job_description, resume)

        # Update user cover letter count
        current_app.db.users.update_one(
            {'_id': current_user.id},
            {'$inc': {'cover_letter_count': 1}}
        )

        return render_template('cover_letter_result.html', cover_letter=cover_letter)

    # Get user's resumes
    resumes = Resume.get_by_user(current_user.id)
    return render_template('generate_cover_letter.html', resumes=resumes)

@main.route('/job-tracker', methods=['GET', 'POST'])
@login_required
def job_tracker():
    if request.method == 'POST':
        company_name = request.form.get('company_name')
        job_title = request.form.get('job_title')
        application_date = request.form.get('application_date')
        notes = request.form.get('notes')

        job_data = {
            'user_id': current_user.id,
            'company_name': company_name,
            'job_title': job_title,
            'application_date': datetime.strptime(application_date, '%Y-%m-%d') if application_date else datetime.utcnow(),
            'status': 'applied',
            'notes': notes,
            'created_at': datetime.utcnow()
        }

        current_app.db.job_applications.insert_one(job_data)
        flash('Job application added successfully!', 'success')
        return redirect(url_for('main.job_tracker'))

    jobs = JobApplication.get_by_user(current_user.id)
    return render_template('job_tracker.html', jobs=jobs)

@main.route('/pricing')
def pricing():
    return render_template('pricing.html')

@main.route('/referrals')
@login_required
def referrals():
    referrals = Referral.get_referrals_by_user(current_user.id)
    successful_referrals = Referral.count_successful_referrals(current_user.id)
    referral_link = f"{request.host_url}register?ref={current_user.referral_code}"

    return render_template('referrals.html',
                         referrals=referrals,
                         successful_referrals=successful_referrals,
                         referral_link=referral_link)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'pdf', 'doc', 'docx'}

def parse_cv(file_path):
    """
    Parse CV using AI services to extract structured information
    """
    try:
        import PyPDF2
        from docx import Document
        import os
        from datetime import datetime

        # Extract text from file
        text = ""
        file_extension = os.path.splitext(file_path)[1].lower()

        if file_extension == '.pdf':
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    text += page.extract_text() + "\n"
        elif file_extension in ['.docx', '.doc']:
            doc = Document(file_path)
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
        else:
            raise ValueError("Unsupported file format")

        # Use AI to parse the extracted text
        parsed_data = parse_cv_with_ai(text)

        return parsed_data

    except Exception as e:
        print(f"Error parsing CV: {e}")
        # Fallback to basic parsing
        return {
            'name': 'Unknown',
            'email': '',
            'phone': '',
            'experience': [],
            'education': [],
            'skills': [],
            'raw_text': text if 'text' in locals() else ''
        }


def parse_cv_with_ai(text):
    """
    Use AI services to parse CV text and extract structured information
    """
    try:
        # Try different AI services in order of preference
        if current_app.config.get('GEMINI_API_KEY'):
            return parse_with_gemini(text)
        elif current_app.config.get('OPENROUTER_API_KEY'):
            return parse_with_openrouter(text)
        elif current_app.config.get('GROQ_API_KEY'):
            return parse_with_groq(text)
        else:
            # Fallback to basic regex parsing
            return parse_with_regex(text)
    except Exception as e:
        print(f"AI parsing failed: {e}")
        return parse_with_regex(text)


def parse_with_gemini(text):
    """Parse CV using Google Gemini AI"""
    try:
        import google.generativeai as genai

        genai.configure(api_key=current_app.config['GEMINI_API_KEY'])
        model = genai.GenerativeModel('gemini-pro')

        prompt = f"""
        Parse the following CV/resume text and extract structured information in JSON format:

        {text[:4000]}  # Limit text length

        Return a JSON object with the following structure:
        {{
            "name": "Full Name",
            "email": "email@example.com",
            "phone": "+1234567890",
            "experience": [
                {{
                    "job_title": "Job Title",
                    "company": "Company Name",
                    "duration": "Start Date - End Date",
                    "description": "Job description"
                }}
            ],
            "education": [
                {{
                    "degree": "Degree Name",
                    "institution": "Institution Name",
                    "year": "Graduation Year"
                }}
            ],
            "skills": ["Skill 1", "Skill 2", "Skill 3"]
        }}

        If information is not available, use empty strings or empty arrays.
        """

        response = model.generate_content(prompt)
        import json
        result = json.loads(response.text.strip('`json\n'))

        return result

    except Exception as e:
        print(f"Gemini parsing failed: {e}")
        raise


def parse_with_openrouter(text):
    """Parse CV using OpenRouter API"""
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
                "content": f"Parse this CV text into structured JSON: {text[:3000]}"
            }]
        }

        response = requests.post('https://openrouter.ai/api/v1/chat/completions', json=data, headers=headers)
        result = response.json()

        import json
        content = result['choices'][0]['message']['content']
        return json.loads(content)

    except Exception as e:
        print(f"OpenRouter parsing failed: {e}")
        raise


def parse_with_groq(text):
    """Parse CV using Groq API"""
    try:
        from groq import Groq

        client = Groq(api_key=current_app.config['GROQ_API_KEY'])

        chat_completion = client.chat.completions.create(
            messages=[{
                "role": "user",
                "content": f"Parse this CV text into structured JSON format: {text[:3000]}"
            }],
            model="llama3-8b-8192",
        )

        import json
        content = chat_completion.choices[0].message.content
        return json.loads(content)

    except Exception as e:
        print(f"Groq parsing failed: {e}")
        raise


def parse_with_regex(text):
    """Basic regex-based CV parsing as fallback"""
    import re

    # Extract email
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    email_match = re.search(email_pattern, text)
    email = email_match.group(0) if email_match else ''

    # Extract phone
    phone_pattern = r'(\+?\d{1,3}[-.\s]?)?\(?(\d{3})\)?[-.\s]?(\d{3})[-.\s]?(\d{4})'
    phone_match = re.search(phone_pattern, text)
    phone = phone_match.group(0) if phone_match else ''

    # Extract name (first non-empty line, usually the name)
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    name = lines[0] if lines else 'Unknown'

    return {
        'name': name,
        'email': email,
        'phone': phone,
        'experience': [],
        'education': [],
        'skills': [],
        'raw_text': text
    }

def generate_ai_cover_letter(job_description, resume=None):
    """
    Generate AI-powered cover letter based on job description and resume
    """
    try:
        # Try different AI services in order of preference
        if current_app.config.get('GEMINI_API_KEY'):
            return generate_cover_letter_with_gemini(job_description, resume)
        elif current_app.config.get('OPENROUTER_API_KEY'):
            return generate_cover_letter_with_openrouter(job_description, resume)
        elif current_app.config.get('GROQ_API_KEY'):
            return generate_cover_letter_with_groq(job_description, resume)
        else:
            # Fallback to basic template
            return generate_basic_cover_letter(job_description, resume)
    except Exception as e:
        print(f"AI cover letter generation failed: {e}")
        return generate_basic_cover_letter(job_description, resume)


def generate_cover_letter_with_gemini(job_description, resume=None):
    """Generate cover letter using Google Gemini AI"""
    try:
        import google.generativeai as genai

        genai.configure(api_key=current_app.config['GEMINI_API_KEY'])
        model = genai.GenerativeModel('gemini-pro')

        resume_text = ""
        if resume and resume.parsed_data:
            resume_text = f"""
            Resume Information:
            Name: {resume.parsed_data.get('name', 'Unknown')}
            Experience: {resume.parsed_data.get('experience', [])}
            Skills: {resume.parsed_data.get('skills', [])}
            """

        prompt = f"""
        Write a professional cover letter for the following job description:

        Job Description:
        {job_description}

        {resume_text}

        The cover letter should:
        1. Be professional and well-structured
        2. Highlight relevant skills and experience
        3. Show enthusiasm for the role
        4. Be concise (250-350 words)
        5. Include a proper greeting and closing

        Format the cover letter properly with paragraphs and professional language.
        """

        response = model.generate_content(prompt)
        return response.text.strip()

    except Exception as e:
        print(f"Gemini cover letter generation failed: {e}")
        raise


def generate_cover_letter_with_openrouter(job_description, resume=None):
    """Generate cover letter using OpenRouter API"""
    try:
        import requests

        resume_text = ""
        if resume and resume.parsed_data:
            resume_text = f"Resume: {resume.parsed_data}"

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


def generate_cover_letter_with_groq(job_description, resume=None):
    """Generate cover letter using Groq API"""
    try:
        from groq import Groq

        resume_text = ""
        if resume and resume.parsed_data:
            resume_text = f"Resume: {resume.parsed_data}"

        client = Groq(api_key=current_app.config['GROQ_API_KEY'])

        chat_completion = client.chat.completions.create(
            messages=[{
                "role": "user",
                "content": f"Write a professional cover letter for this job description: {job_description}. {resume_text}"
            }],
            model="llama3-8b-8192",
        )

        return chat_completion.choices[0].message.content

    except Exception as e:
        print(f"Groq cover letter generation failed: {e}")
        raise


def generate_basic_cover_letter(job_description, resume=None):
    """Generate a basic cover letter template"""
    name = "Your Name"
    if resume and resume.parsed_data:
        name = resume.parsed_data.get('name', 'Your Name')

    return f"""
Dear Hiring Manager,

I am writing to express my strong interest in the position described in your job posting. With my background and skills, I am confident I would be a valuable addition to your team.

The job description highlights several requirements that align perfectly with my experience and qualifications. I am particularly excited about the opportunity to contribute to your organization's goals and grow professionally in this role.

{'I have experience in ' + ', '.join(resume.parsed_data.get('skills', [])[:3]) + ' which I believe would be directly applicable to this position.' if resume and resume.parsed_data and resume.parsed_data.get('skills') else 'My skills and experience make me well-suited for this opportunity.'}

I would welcome the opportunity to discuss how my background, skills, and enthusiasm can contribute to your team's success. Thank you for considering my application.

Best regards,
{name}
"""