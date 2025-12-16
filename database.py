"""Database module for storing SCC findings and reports."""
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any


class Database:
    """SQLite database for storing SCC findings and remediation reports."""
    
    def __init__(self, db_path: str = "./scc_findings.db"):
        self.db_path = Path(db_path)
        self.conn: Optional[sqlite3.Connection] = None
        
    def connect(self):
        """Connect to the database and create tables if needed."""
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._create_tables()
        
    def _create_tables(self):
        """Create database tables if they don't exist."""
        cursor = self.conn.cursor()
        
        # Table for raw SCC findings
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS findings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                finding_id TEXT UNIQUE NOT NULL,
                category TEXT,
                severity TEXT,
                state TEXT,
                resource_name TEXT,
                project_id TEXT,
                raw_data TEXT NOT NULL,
                received_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                processed BOOLEAN DEFAULT 0
            )
        """)
        
        # Table for remediation reports
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                finding_id TEXT NOT NULL,
                report TEXT NOT NULL,
                generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (finding_id) REFERENCES findings(finding_id)
            )
        """)
        
        # Index for faster lookups
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_finding_id 
            ON findings(finding_id)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_processed 
            ON findings(processed)
        """)
        
        self.conn.commit()
        
    def insert_finding(self, finding_data: Dict[str, Any]) -> bool:
        """
        Insert a new finding into the database.
        
        Args:
            finding_data: The finding data from SCC
            
        Returns:
            True if inserted, False if already exists
        """
        cursor = self.conn.cursor()
        
        # Extract key fields
        finding_id = finding_data.get("finding", {}).get("name", "")
        category = finding_data.get("finding", {}).get("category", "")
        severity = finding_data.get("finding", {}).get("severity", "")
        state = finding_data.get("finding", {}).get("state", "")
        resource_name = finding_data.get("resource", {}).get("name", "")
        project_id = finding_data.get("resource", {}).get("projectDisplayName", "")
        
        try:
            cursor.execute("""
                INSERT INTO findings 
                (finding_id, category, severity, state, resource_name, project_id, raw_data)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (finding_id, category, severity, state, resource_name, project_id, 
                  json.dumps(finding_data)))
            
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            # Finding already exists
            return False
            
    def insert_report(self, finding_id: str, report: str):
        """Insert a remediation report for a finding."""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT INTO reports (finding_id, report)
            VALUES (?, ?)
        """, (finding_id, report))
        
        # Mark finding as processed
        cursor.execute("""
            UPDATE findings 
            SET processed = 1 
            WHERE finding_id = ?
        """, (finding_id,))
        
        self.conn.commit()
        
    def get_unprocessed_findings(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get unprocessed findings from the database."""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM findings 
            WHERE processed = 0 
            ORDER BY received_at ASC 
            LIMIT ?
        """, (limit,))
        
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
        
    def get_finding_with_report(self, finding_id: str) -> Optional[Dict[str, Any]]:
        """Get a finding and its report."""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT f.*, r.report, r.generated_at as report_generated_at
            FROM findings f
            LEFT JOIN reports r ON f.finding_id = r.finding_id
            WHERE f.finding_id = ?
        """, (finding_id,))
        
        row = cursor.fetchone()
        return dict(row) if row else None
        
    def get_all_findings(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get all findings."""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM findings 
            ORDER BY received_at DESC 
            LIMIT ?
        """, (limit,))
        
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
        
    def close(self):
        """Close the database connection."""
        if self.conn:
            self.conn.close()
