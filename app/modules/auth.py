import os
from flask_login import LoginManager, UserMixin

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.session_protection = 'strong'

# In-memory user store; override via ENV if you like
USERS = {
    os.environ.get('ADMIN_USER', 'admin'): 
    os.environ.get('ADMIN_PASS', 'secret')
}

class User(UserMixin):
    def __init__(self, username):
        self.id = username

@login_manager.user_loader
def load_user(user_id):
    if user_id in USERS:
        return User(user_id)
    return None

def init_auth(app):
    login_manager.init_app(app)
