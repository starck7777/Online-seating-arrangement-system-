# Online Examination Seating & Hall Allocation

## Desktop App
1. Create and activate the virtual environment in `backend`:
   - `cd backend`
   - `python -m venv .venv`
   - `.venv\Scripts\activate`
2. Install dependencies:
   - `pip install -r requirements.txt`
3. Start the native desktop app from the project root:
   - `pythonw desktop_app_entry.pyw`
4. To build a real Windows executable application:
   - Use [BUILD_WINDOWS_APP.txt](/c:/Users/bhupe/OneDrive/Desktop/online%20seating%20management/online%20seating%20management/BUILD_WINDOWS_APP.txt)
   - Build uses [exam_seating_desktop.spec](/c:/Users/bhupe/OneDrive/Desktop/online%20seating%20management/online%20seating%20management/exam_seating_desktop.spec)
   - You can also run [build_windows_app.bat](/c:/Users/bhupe/OneDrive/Desktop/online%20seating%20management/online%20seating%20management/build_windows_app.bat)
   - For a full Windows-style release folder and Desktop shortcut, run [prepare_windows_release.bat](/c:/Users/bhupe/OneDrive/Desktop/online%20seating%20management/online%20seating%20management/prepare_windows_release.bat)
5. The desktop app now shows the exact portal UI inside its own desktop window.
6. The internal local server is hidden from the user.
7. An optional small launcher is also available with `python desktop_launcher.py`.

## Setup (SQLite)
1. Create database:
   - From project root: `sqlite3 backend\exam_seating.db < sql\schema.sql`
2. Install backend deps:
   - `cd backend`
   - `python -m venv .venv`
   - `.venv\Scripts\activate`
   - `pip install -r requirements.txt`
3. Configure `.env` if needed (DB_PATH).
4. Run server:
   - `python app.py`
5. Open browser: http://127.0.0.1:5001

## Excel Import Workflow
1. Open `http://127.0.0.1:5001/import`
2. Upload Excel files for `students`, `halls`, and `exams`
3. After import, open `http://127.0.0.1:5001/allocation` to assign seats and halls to students

## Expected Excel Columns
- Students: `name`, `reg_no`, `department`
- Halls: `hall_name`, `capacity`
- Exams: `exam_name`, `exam_date`, `exam_time`

## Notes
- Supported file types: `.xlsx`, `.xlsm`
- The first row must contain column headers
- Valid departments: `CSE`, `ECE`, `EEE`, `MECH`, `CIVIL`, `IT`
- Blank exam time defaults to `10:00:00`
