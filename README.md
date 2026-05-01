# Eden - College Management System

Eden is a comprehensive College Management System built with Flask and SQLite. It provides a robust platform for managing students, faculty, departments, and administrative tasks.

## 🚀 Features

- **Admin Dashboard**: Manage college-wide and department-specific data.
- **Student Management**: Register students, track attendance, and manage academic records.
- **Faculty Management**: Organize faculty details, designations, and department assignments.
- **Departmental Organization**: Manage department heads (HODs), vision, mission, and outcomes (PEO/PSO).
- **Secure Authentication**: Password hashing using `bcrypt`.
- **Relational Database**: Structured SQLite database for efficient data handling.

## 🛠️ Tech Stack

- **Backend**: Python, Flask
- **Database**: SQLite
- **Security**: bcrypt
- **Frontend**: HTML5, CSS3, Jinja2 (Templates)

## 📋 Prerequisites

- Python 3.x
- pip (Python package manager)

## 🔧 Installation & Setup

1. **Clone the Repository**:
   ```bash
   git clone https://github.com/yourusername/eden.git
   cd eden
   ```

2. **Create and Activate a Virtual Environment**:
   ```bash
   python -m venv venv
   # On Windows:
   .\venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Initialize the Database and Run the Application**:
   Run the application once to create the database file and schema.
   ```bash
   python run.py
   ```

5. **Seed the Admin Account**:
   Open a new terminal (with the virtual environment activated) and run the setup script to create a default admin user.
   ```bash
   python temp.py
   ```

## 🔑 Login Credentials

After running `temp.py`, you can log in as a **College Admin** at `http://localhost:5000/admin/login` using:

- **Username**: [EMAIL_ADDRESS]`
- **Password**: `password@123`

## 📂 Project Structure

- `app/`: Core application logic (routes, models, database helpers).
- `app/static/`: CSS, JavaScript, and image assets.
- `app/templates/`: Jinja2 HTML templates.
- `run.py`: Application entry point.
- `temp.py`: Initialization script for default data.
- `requirements.txt`: List of Python dependencies.