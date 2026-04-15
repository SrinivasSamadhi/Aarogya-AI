#!/usr/bin/env python3
"""
Database Backup Script for AarogyaAI
Automatically backs up the SQLite database with timestamp
Keeps last 7 backups
"""

import os
import shutil
import sqlite3
from datetime import datetime
import glob

# Configuration
DB_NAME = 'medical_app.db'
BACKUP_DIR = 'backups'
MAX_BACKUPS = 7

def create_backup():
    """Create a timestamped backup of the database"""
    # Get current directory
    current_dir = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(current_dir, DB_NAME)
    
    # Check if database exists
    if not os.path.exists(db_path):
        print(f"❌ Error: Database file '{DB_NAME}' not found!")
        return False
    
    # Create backup directory if it doesn't exist
    backup_path = os.path.join(current_dir, BACKUP_DIR)
    os.makedirs(backup_path, exist_ok=True)
    
    # Generate timestamp
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_filename = f'{DB_NAME.replace(".db", "")}_{timestamp}.db'
    backup_file = os.path.join(backup_path, backup_filename)
    
    try:
        # Perform backup using SQLite's backup API (safer than file copy)
        source_conn = sqlite3.connect(db_path)
        backup_conn = sqlite3.connect(backup_file)
        
        with backup_conn:
            source_conn.backup(backup_conn)
        
        source_conn.close()
        backup_conn.close()
        
        # Get file size
        file_size = os.path.getsize(backup_file) / 1024  # KB
        
        print(f"✅ Backup created successfully!")
        print(f"   File: {backup_filename}")
        print(f"   Size: {file_size:.2f} KB")
        print(f"   Location: {backup_path}")
        
        # Clean up old backups
        cleanup_old_backups(backup_path)
        
        return True
        
    except Exception as e:
        print(f"❌ Backup failed: {str(e)}")
        return False

def cleanup_old_backups(backup_path):
    """Remove old backups, keeping only the most recent MAX_BACKUPS"""
    # Get all backup files
    backup_pattern = os.path.join(backup_path, f'{DB_NAME.replace(".db", "")}_*.db')
    backup_files = sorted(glob.glob(backup_pattern), reverse=True)
    
    # Remove old backups
    if len(backup_files) > MAX_BACKUPS:
        removed_count = 0
        for old_backup in backup_files[MAX_BACKUPS:]:
            try:
                os.remove(old_backup)
                removed_count += 1
            except Exception as e:
                print(f"⚠️  Could not remove old backup {old_backup}: {e}")
        
        if removed_count > 0:
            print(f"🗑️  Removed {removed_count} old backup(s)")

def list_backups():
    """List all available backups"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    backup_path = os.path.join(current_dir, BACKUP_DIR)
    
    if not os.path.exists(backup_path):
        print("No backups found.")
        return
    
    backup_pattern = os.path.join(backup_path, f'{DB_NAME.replace(".db", "")}_*.db')
    backup_files = sorted(glob.glob(backup_pattern), reverse=True)
    
    if not backup_files:
        print("No backups found.")
        return
    
    print(f"\n📦 Available backups ({len(backup_files)}):")
    print("-" * 60)
    for i, backup_file in enumerate(backup_files, 1):
        filename = os.path.basename(backup_file)
        file_size = os.path.getsize(backup_file) / 1024  # KB
        mod_time = datetime.fromtimestamp(os.path.getmtime(backup_file))
        print(f"{i}. {filename}")
        print(f"   Size: {file_size:.2f} KB | Created: {mod_time.strftime('%Y-%m-%d %H:%M:%S')}")

def restore_backup(backup_filename):
    """Restore database from a backup file"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    backup_file = os.path.join(current_dir, BACKUP_DIR, backup_filename)
    db_path = os.path.join(current_dir, DB_NAME)
    
    if not os.path.exists(backup_file):
        print(f"❌ Backup file '{backup_filename}' not found!")
        return False
    
    try:
        # Create a safety backup of current database
        safety_backup = f"{db_path}.before_restore_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        shutil.copy2(db_path, safety_backup)
        print(f"🔒 Safety backup created: {os.path.basename(safety_backup)}")
        
        # Restore from backup
        shutil.copy2(backup_file, db_path)
        print(f"✅ Database restored from: {backup_filename}")
        return True
        
    except Exception as e:
        print(f"❌ Restore failed: {str(e)}")
        return False

if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == 'list':
            list_backups()
        elif command == 'restore' and len(sys.argv) > 2:
            restore_backup(sys.argv[2])
        else:
            print("Usage:")
            print("  python backup_db.py          - Create a new backup")
            print("  python backup_db.py list     - List all backups")
            print("  python backup_db.py restore <filename> - Restore from backup")
    else:
        # Default: create backup
        create_backup()
