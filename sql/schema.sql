CREATE TABLE IF NOT EXISTS Students (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  reg_no TEXT NOT NULL UNIQUE,
  department TEXT NOT NULL DEFAULT 'CSE',
  CHECK (length(reg_no) BETWEEN 6 AND 12),
  CHECK (name <> ''),
  CHECK (department IN ('CSE','ECE','EEE','MECH','CIVIL','IT'))
);

CREATE TABLE IF NOT EXISTS Halls (
  hall_id INTEGER PRIMARY KEY AUTOINCREMENT,
  hall_name TEXT NOT NULL UNIQUE,
  capacity INTEGER NOT NULL,
  CHECK (capacity > 0),
  CHECK (capacity <= 100),
  CHECK (hall_name <> '')
);

CREATE TABLE IF NOT EXISTS Exam (
  exam_id INTEGER PRIMARY KEY AUTOINCREMENT,
  exam_name TEXT NOT NULL UNIQUE,
  exam_date TEXT NOT NULL,
  exam_time TEXT NOT NULL DEFAULT '10:00:00',
  CHECK (date(exam_date) IS NOT NULL)
);

CREATE TABLE IF NOT EXISTS Allocation (
  alloc_id INTEGER PRIMARY KEY AUTOINCREMENT,
  reg_no TEXT NOT NULL,
  hall_id INTEGER NOT NULL,
  exam_id INTEGER NOT NULL,
  seat_no INTEGER NOT NULL,
  FOREIGN KEY (reg_no) REFERENCES Students(reg_no),
  FOREIGN KEY (hall_id) REFERENCES Halls(hall_id),
  FOREIGN KEY (exam_id) REFERENCES Exam(exam_id),
  UNIQUE (reg_no, exam_id),
  UNIQUE (hall_id, seat_no, exam_id),
  CHECK (seat_no > 0),
  CHECK (seat_no <= 100)
);
