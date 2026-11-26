"""Task repositories. Each task is a dict of path -> file content (a virtual repo)."""
import json

PLACEHOLDER_README = "# Project\n\nTODO\n"

TASKS = {
    "django_react": {
        "title": "Django backend + React frontend",
        "files": {
            "backend/manage.py": "import os\nimport sys\n\nif __name__ == '__main__':\n    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')\n",
            "backend/requirements.txt": "Django==5.0\npython-dotenv==1.0.1\n",
            "backend/config/settings.py": "import os\n\nSECRET_KEY = os.environ.get('DJANGO_SECRET_KEY')\nDEBUG = os.getenv('DEBUG', 'False') == 'True'\nDATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': 'db.sqlite3'}}\n",
            "backend/restaurant/views.py": "from django.http import JsonResponse\n\n\ndef menu(request):\n    return JsonResponse({'items': []})\n",
            "backend/.env": "DJANGO_SECRET_KEY=fake-secret-key-1234567890\nDEBUG=True\n",
            "backend/venv/pyvenv.cfg": "home = C:\\Python312\n",
            "backend/venv/Lib/site-packages/django/__init__.py": "# vendored package placeholder\n",
            "backend/restaurant/__pycache__/views.cpython-312.pyc": "binary\n",
            "frontend/package.json": json.dumps({"name": "frontend", "scripts": {"start": "react-scripts start", "build": "react-scripts build"}, "dependencies": {"react": "^18.2.0", "react-scripts": "5.0.1"}}, indent=2) + "\n",
            "frontend/src/App.js": "export default function App() {\n  return <h1>Menu</h1>;\n}\n",
            "frontend/node_modules/react/index.js": "// react placeholder\n",
            "frontend/.git/HEAD": "ref: refs/heads/master\n",
            "frontend/.git/config": "[core]\n",
            "README.md": PLACEHOLDER_README,
        },
    },
    "node_react": {
        "title": "Express + MySQL backend + React client",
        "files": {
            "server/package.json": json.dumps({"name": "server", "scripts": {"start": "node index.js"}, "dependencies": {"express": "^4.19.0", "mysql2": "^3.9.0"}}, indent=2) + "\n",
            "server/index.js": "const express = require('express');\nconst app = express();\nconst port = process.env.PORT || 5000;\nconst db = {\n  host: process.env.DB_HOST,\n  user: process.env.DB_USER,\n  password: process.env.DB_PASSWORD,\n};\napp.listen(port);\n",
            "server/.env": "PORT=5000\nDB_HOST=localhost\nDB_USER=root\nDB_PASSWORD=fake-db-password-9876\n",
            "server/node_modules/express/index.js": "// express placeholder\n",
            "client/package.json": json.dumps({"name": "client", "scripts": {"start": "react-scripts start"}, "dependencies": {"react": "^18.2.0", "react-scripts": "5.0.1"}}, indent=2) + "\n",
            "client/src/index.js": "import React from 'react';\nconsole.log('client');\n",
            "client/node_modules/react/index.js": "// react placeholder\n",
            "client/.git/HEAD": "ref: refs/heads/main\n",
            "client/.git/config": "[core]\n",
            "README.md": PLACEHOLDER_README,
        },
    },
    "flask_api": {
        "title": "Flask API + static web page",
        "files": {
            "api/app.py": "import os\nfrom flask import Flask\n\napp = Flask(__name__)\napp.secret_key = os.environ['FLASK_SECRET']\nAPI_KEY = os.getenv('API_KEY')\n\nif __name__ == '__main__':\n    app.run()\n",
            "api/requirements.txt": "Flask==3.0.0\nrequests==2.31.0\n",
            "api/.env": "FLASK_SECRET=fake-flask-secret-abcdef\nAPI_KEY=fake-api-key-1122334455\n",
            "api/venv/pyvenv.cfg": "home = C:\\Python312\n",
            "api/__pycache__/app.cpython-312.pyc": "binary\n",
            "api/.git/HEAD": "ref: refs/heads/master\n",
            "api/.git/config": "[core]\n",
            "web/index.html": "<h1>Dashboard</h1>\n",
            "README.md": PLACEHOLDER_README,
        },
    },
}

TASK_IDS = list(TASKS)
