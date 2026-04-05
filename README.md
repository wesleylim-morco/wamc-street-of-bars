# To add new libraries:
   activate venv
    install library
    pip freeze > requirements.txt

Project setup

1. Open terminal in the project folder

2. Create virtual environment:

   * Windows: `python -m venv venv`
   * Mac/Linux: `python3 -m venv venv`

3. Activate virtual environment:

   * Windows: `venv\Scripts\activate`
   * Mac/Linux: `source venv/bin/activate`

4. Install dependencies:

   * `pip install -r requirements.txt`

5. Create Database

   * Change line 321 to personal MYSQL password
   * `python create_wamc_database.py`

6. Edit database login

   * In `model/db.py`: change line 11 to personal MYSQL password


7. Run the application:

   * `python app/main.py`
