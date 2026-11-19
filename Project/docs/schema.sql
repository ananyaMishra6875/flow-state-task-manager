CREATE TABLE IF NOT EXISTS ToDoData (
    item VARCHAR(255) PRIMARY KEY,
    type VARCHAR(255),
    started DATETIME,
    due DATETIME,
    done DATETIME,
    priority VARCHAR(10) NULL
);