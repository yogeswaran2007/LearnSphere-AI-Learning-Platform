-- Run this against the TiDB Cloud database named learnsphere.
-- Creates certificate storage, then creates assessment tables and seeds the 10 questions per course.
CREATE TABLE IF NOT EXISTS certificates (
  certificate_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
  student_id INT NOT NULL,
  course_id INT NOT NULL,
  certificate_code VARCHAR(80) NOT NULL UNIQUE,
  issued_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_certificate_student_course (student_id, course_id),
  CONSTRAINT fk_certificate_student FOREIGN KEY (student_id) REFERENCES users(user_id) ON DELETE CASCADE,
  CONSTRAINT fk_certificate_course FOREIGN KEY (course_id) REFERENCES courses(course_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS assessment_questions (
  question_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
  course_id INT NOT NULL,
  question_text TEXT NOT NULL,
  option_a VARCHAR(500) NOT NULL,
  option_b VARCHAR(500) NOT NULL,
  option_c VARCHAR(500) NOT NULL,
  option_d VARCHAR(500) NOT NULL,
  correct_option CHAR(1) NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_assessment_course FOREIGN KEY (course_id) REFERENCES courses(course_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS assessment_attempts (
  attempt_id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
  student_id INT NOT NULL,
  course_id INT NOT NULL,
  score INT NOT NULL,
  passed TINYINT(1) NOT NULL DEFAULT 0,
  answers_json LONGTEXT NULL,
  attempted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_attempt_student_course (student_id, course_id),
  CONSTRAINT fk_attempt_student FOREIGN KEY (student_id) REFERENCES users(user_id) ON DELETE CASCADE,
  CONSTRAINT fk_attempt_course FOREIGN KEY (course_id) REFERENCES courses(course_id) ON DELETE CASCADE
);

-- Run after confirming courses 1-6 are the intended published courses.
-- This replaces only assessment question rows; it preserves users, courses, enrollments, progress, attempts and certificates.
START TRANSACTION;
DELETE FROM assessment_questions;
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (1, 'Which keyword defines a function in Python?', 'func', 'def', 'function', 'define', 'B');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (1, 'Which type stores True or False?', 'int', 'str', 'bool', 'list', 'C');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (1, 'Which symbol starts a Python comment?', '//', '#', '<!--', '**', 'B');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (1, 'What does input() return by default?', 'int', 'float', 'str', 'bool', 'C');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (1, 'Which collection is ordered and mutable?', 'tuple', 'set', 'list', 'frozenset', 'C');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (1, 'Which operator checks equality?', '=', '==', '!=', '>=', 'B');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (1, 'Which loop iterates over a sequence?', 'for', 'switch', 'repeat-until', 'select', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (1, 'What is len([2,4,6])?', '2', '3', '4', '6', 'B');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (1, 'Which block handles exceptions?', 'catch', 'except', 'error', 'final', 'B');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (1, 'Which keyword creates a class?', 'object', 'struct', 'class', 'new', 'C');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (2, 'What does supervised learning use?', 'Rewards only', 'Labeled data', 'No examples', 'Random hardware', 'B');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (2, 'Which task predicts a continuous value?', 'Classification', 'Clustering', 'Regression', 'Association', 'C');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (2, 'What is a trained model?', 'A mapping learned from data', 'A database table', 'A browser', 'A language', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (2, 'Why split data into train and test sets?', 'Increase file size', 'Evaluate generalization', 'Remove labels', 'Avoid cleaning', 'B');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (2, 'What is overfitting?', 'Model memorizes training data', 'Model has no parameters', 'Data is sorted', 'Labels are missing', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (2, 'Which metric is common for classification?', 'Accuracy', 'Mean only', 'Pixel count', 'File size', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (2, 'What is a feature?', 'Input variable', 'Final report', 'Database password', 'Server port', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (2, 'What does clustering do?', 'Groups similar examples', 'Predicts exact labels only', 'Encrypts files', 'Sorts columns', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (2, 'Why normalize features?', 'Put values on comparable scales', 'Delete rows', 'Create labels', 'Increase duplicates', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (2, 'What is a test set used for?', 'Final unbiased evaluation', 'Training every epoch', 'Storing passwords', 'Drawing UI', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (3, 'Which Python library is used for tabular data?', 'Pandas', 'Pygame', 'Tkinter', 'Turtle', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (3, 'Which structure represents a Pandas table?', 'Tensor', 'DataFrame', 'Queue', 'Tree', 'B');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (3, 'What does data cleaning address?', 'Missing or inconsistent values', 'Screen brightness', 'CPU heat', 'Browser history', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (3, 'Which library supports numerical arrays?', 'Flask', 'NumPy', 'Django', 'BeautifulSoup', 'B');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (3, 'Which method previews first rows?', 'head()', 'tailor()', 'showall()', 'firstrow()', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (3, 'Which chart shows distribution?', 'Histogram', 'Pie only', 'Network map', 'Gantt chart', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (3, 'What does groupby() help with?', 'Grouped summaries', 'Password hashing', 'Web routing', 'Image editing', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (3, 'What is a CSV?', 'Comma-separated values file', 'Video codec', 'Database engine', 'Image format', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (3, 'What does isna() identify?', 'Missing values', 'Duplicates only', 'Outliers only', 'Column names', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (3, 'Why document analysis steps?', 'Reproducibility', 'Hide assumptions', 'Increase file size', 'Remove validation', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (4, 'React is mainly used to build what?', 'Database servers', 'User interfaces', 'Operating systems', 'Device drivers', 'B');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (4, 'What is a React component?', 'Reusable UI building block', 'SQL command', 'Browser extension', 'Network cable', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (4, 'Which hook stores component state?', 'useFetch', 'useState', 'useRoute', 'useServer', 'B');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (4, 'What are props used for?', 'Passing data to components', 'Creating databases', 'Starting servers', 'Editing CSS files', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (4, 'What syntax does React use to describe UI?', 'JSX', 'SQL', 'XML schema', 'Bash', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (4, 'Why use keys when rendering lists?', 'Help identify items between renders', 'Encrypt list values', 'Sort automatically', 'Hide elements', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (4, 'Which event handles a button click?', 'onClick', 'onHoverOnly', 'onLoadSQL', 'onPressDB', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (4, 'Are props directly mutable by a child?', 'Yes always', 'No, treat as read-only', 'Only in CSS', 'Only in SQL', 'B');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (4, 'Which hook performs side effects?', 'useEffect', 'useArray', 'useClass', 'useHTML', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (4, 'What does conditional rendering do?', 'Shows UI based on conditions', 'Creates database tables', 'Compiles Python', 'Hosts API', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (5, 'AI stands for what?', 'Automated Internet', 'Artificial Intelligence', 'Advanced Interface', 'Applied Integration', 'B');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (5, 'Which is an AI task?', 'Image recognition', 'Charging battery', 'Formatting disk', 'Printing paper', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (5, 'NLP focuses on what?', 'Human language', 'Network cables', 'Power supplies', 'Screen pixels only', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (5, 'What is training data used for?', 'Teach model patterns', 'Install OS', 'Create password', 'Compress image', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (5, 'Computer vision works primarily with?', 'Images and video', 'Relational joins', 'Audio cables', 'Keyboard layouts', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (5, 'What is a chatbot example of?', 'Conversational AI', 'File system', 'Compiler', 'Router', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (5, 'Why evaluate AI systems?', 'Measure performance and limitations', 'Guarantee perfection', 'Remove all data', 'Avoid testing', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (5, 'What can biased data cause?', 'Unfair model outcomes', 'Faster charging', 'Larger monitor', 'More storage', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (5, 'What is generative AI designed to do?', 'Create new content', 'Only sort folders', 'Only route packets', 'Only print files', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (5, 'Why is human oversight important?', 'Review consequential outputs', 'Make models invisible', 'Avoid documentation', 'Delete datasets', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (6, 'What does frontend development create?', 'User-facing interface', 'Only backups', 'Power circuits', 'Network hardware', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (6, 'What is the role of a backend?', 'Server-side logic and data', 'Display icons only', 'Replace browser', 'Edit photos', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (6, 'Which language queries relational databases?', 'HTML', 'SQL', 'CSS', 'SVG', 'B');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (6, 'What does an API allow?', 'Software systems to communicate', 'Monitor to turn on', 'File to print itself', 'Keyboard to charge', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (6, 'What does HTTP GET usually do?', 'Retrieve a resource', 'Delete database', 'Compile CSS', 'Hash password', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (6, 'What does a primary key do?', 'Uniquely identifies a row', 'Stores images only', 'Encrypts network', 'Styles a page', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (6, 'What does a foreign key represent?', 'Relationship to another table', 'A CSS selector', 'A video codec', 'A user password', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (6, 'Why use parameterized SQL?', 'Reduce SQL injection risk', 'Make queries colorful', 'Skip authentication', 'Increase duplicates', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (6, 'What is authentication?', 'Verifying user identity', 'Choosing page color', 'Sorting records', 'Compressing images', 'A');
INSERT INTO assessment_questions (course_id, question_text, option_a, option_b, option_c, option_d, correct_option) VALUES (6, 'What is authorization?', 'Checking permitted actions', 'Creating usernames', 'Loading CSS', 'Starting browser', 'A');
COMMIT;
-- Expected: 60 rows total, 10 per course.
SELECT course_id, COUNT(*) AS question_count FROM assessment_questions GROUP BY course_id ORDER BY course_id;
