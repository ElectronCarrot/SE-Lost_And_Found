# user interface layer: web pages, mock login, role checks
# run this to start site


# User interface layer: starts the website and registers routes

from flask import Flask

app = Flask(__name__)
app.secret_key = "replace-this-with-a-secret-key"

# Import route blueprints
from routes.items import items_bp
from routes.login import login_bp
from routes.reports import reports_bp
from routes.claims import claims_bp
from routes.item_registration import item_registration_bp

# Register routes
app.register_blueprint(items_bp)
app.register_blueprint(login_bp)
app.register_blueprint(reports_bp)
app.register_blueprint(claims_bp)
app.register_blueprint(item_registration_bp)


if __name__ == "__main__":
    app.run(debug=True)
