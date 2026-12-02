-- Demo data for demo_video_script.md. Uses its own database: running it again resets the demo.
DROP DATABASE IF EXISTS flow_state_demo;
CREATE DATABASE flow_state_demo;
USE flow_state_demo;

CREATE TABLE ToDoData (
    item VARCHAR(255) PRIMARY KEY,
    type VARCHAR(255),
    started DATETIME,
    due DATETIME,
    done DATETIME,
    priority VARCHAR(10) NULL
);

INSERT INTO ToDoData (item, type, started, due, done, priority) VALUES
('Chemistry quiz review', 'School',   NOW() - INTERVAL 5 DAY, TIMESTAMP(CURDATE() - INTERVAL 2 DAY, '17:00:00'), NULL, 'Medium'),
('Math problem set',      'School',   NOW() - INTERVAL 3 DAY, TIMESTAMP(CURDATE(), '23:59:00'), NULL, 'Medium'),
('Physics lab report',    'School',   NOW() - INTERVAL 3 DAY, TIMESTAMP(CURDATE(), '23:59:00'), NULL, 'High'),
('Robotics club meeting', 'Club',     NOW() - INTERVAL 1 DAY, TIMESTAMP(CURDATE() + INTERVAL 1 DAY, '18:30:00'), NULL, 'Low'),
('Buy concert tickets',   'Personal', NOW() - INTERVAL 1 DAY, '2026-12-11 12:00:00', NULL, NULL),
('Linear algebra final',  'School',   NOW() - INTERVAL 1 DAY, '2026-12-15 09:00:00', NULL, 'High'),
('Co-op resume draft',    'Personal', '2026-11-16 10:00:00',  '2026-11-20 17:00:00', '2026-11-19 20:15:00', 'High');
