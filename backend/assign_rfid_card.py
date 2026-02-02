#!/usr/bin/env python3
"""
Quick script to assign RFID card to existing user
"""

import sys
from database import SessionLocal
import models

def assign_rfid_to_user(user_name, rfid_uid):
    """Assign RFID UID to a user"""
    db = SessionLocal()
    
    try:
        # Find user by name
        user = db.query(models.User).filter(models.User.full_name == user_name).first()
        
        if not user:
            print(f"❌ User not found: {user_name}")
            print("\nAvailable users:")
            all_users = db.query(models.User).all()
            for u in all_users:
                print(f"  - {u.full_name}")
            return False
        
        # Check if RFID already assigned to another user
        existing_user = db.query(models.User).filter(
            models.User.rfid_uid == rfid_uid.upper().strip()
        ).first()
        
        if existing_user and existing_user.id != user.id:
            print(f"⚠️  RFID '{rfid_uid}' is already assigned to: {existing_user.full_name}")
            confirm = input("Do you want to reassign it? (yes/no): ").strip().lower()
            if confirm != 'yes':
                print("❌ Cancelled")
                return False
        
        # Assign RFID
        old_rfid = user.rfid_uid
        user.rfid_uid = rfid_uid.upper().strip()
        db.commit()
        
        print(f"\n✅ Success!")
        print(f"   User: {user.full_name}")
        print(f"   Old RFID: {old_rfid or 'None'}")
        print(f"   New RFID: {user.rfid_uid}")
        print(f"\n🎉 RFID card assigned! Try tapping your card now.")
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        db.rollback()
        return False
    finally:
        db.close()

if __name__ == "__main__":
    print("=" * 70)
    print("🔧 RFID Card Assignment Tool")
    print("=" * 70)
    print()
    
    if len(sys.argv) == 3:
        user_name = sys.argv[1]
        rfid_uid = sys.argv[2]
        assign_rfid_to_user(user_name, rfid_uid)
    else:
        print("Usage:")
        print("  python3 assign_rfid_card.py 'User Name' 'RFID_UID'")
        print()
        print("Example:")
        print("  python3 assign_rfid_card.py 'Kalambat jr.' '7FC916E7'")
        print()
        print("To find your card UID:")
        print("  1. Tap your card on ACR1281U")
        print("  2. Check ACR bridge logs: tail -f /tmp/acr_bridge.log")
        print("  3. Look for: 🆔 RFID Card Detected: XXXXXXXXX")

