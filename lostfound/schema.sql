--Database layer, table definitions
CREATE TABLE Users (
  net_id TEXT PRIMARY KEY,
  password TEXT NOT NULL,
  name TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('STUDENT', 'EMPLOYEE'))
  );
  
CREATE TABLE Items (
    item_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    description TEXT,
    date_found DATE NOT NULL,
    found_location TEXT,
    image_path TEXT,
    registered_by TEXT NOT NULL,
    FOREIGN KEY (registered_by) REFERENCES Users(net_id)
);

CREATE TABLE Report (
    report_id INTEGER PRIMARY KEY AUTOINCREMENT,
    net_id TEXT NOT NULL,
    item_name TEXT NOT NULL,
    category TEXT NOT NULL,
    description TEXT,
    date_lost DATE NOT NULL,
    status TEXT NOT NULL DEFAULT 'OPEN',
    FOREIGN KEY (net_id) REFERENCES Users(net_id)
);

CREATE TABLE Claim (
    item_id INTEGER NOT NULL,
    net_id TEXT NOT NULL,
    status TEXT NOT NULL,
    PRIMARY KEY (item_id, net_id),
    FOREIGN KEY (item_id) REFERENCES Items(item_id),
    FOREIGN KEY (net_id) REFERENCES Users(net_id)
);
