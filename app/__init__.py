from flask import Flask
from flask_login import LoginManager
from flask_cors import CORS
from pymongo import MongoClient
from config import config

try:
    import mysql.connector
    MYSQL_AVAILABLE = True
except ImportError:
    MYSQL_AVAILABLE = False
    print("Warning: MySQL connector not available. MySQL features will be disabled.")

login_manager = LoginManager()

def create_app(config_name='default'):
    app = Flask(__name__, template_folder='../templates', static_folder='../static')
    app.config.from_object(config[config_name])

    # Initialize extensions
    CORS(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'

    # Database connections
    if app.config['MONGODB_URI']:
        app.mongodb_client = MongoClient(app.config['MONGODB_URI'])
        app.db = app.mongodb_client.get_database()

    if app.config['MYSQL_HOST'] and MYSQL_AVAILABLE:
        app.mysql_conn = mysql.connector.connect(
            host=app.config['MYSQL_HOST'],
            user=app.config['MYSQL_USER'],
            password=app.config['MYSQL_PASSWORD'],
            database=app.config['MYSQL_DB']
        )
    else:
        app.mysql_conn = None

    # Register blueprints
    from .auth import auth as auth_blueprint
    app.register_blueprint(auth_blueprint, url_prefix='/auth')

    from .main import main as main_blueprint
    app.register_blueprint(main_blueprint)

    from .api import api as api_blueprint
    app.register_blueprint(api_blueprint, url_prefix='/api')

    return app

@login_manager.user_loader
def load_user(user_id):
    from .models import User
    return User.get_by_id(user_id)