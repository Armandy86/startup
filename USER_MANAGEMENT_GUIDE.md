# 🎓 User Management Guide - Centralized Database System

## ✅ **System Status**
Your system is now configured for **centralized database management**. Everything syncs automatically!

---

## 📊 **3 Ways to Manage Users**

### **Method 1: Web Admin Panel (Easiest)**

Open the admin interface in your browser:
```
file:///Users/armandybollozos/Desktop/startupmac/backend/admin_manage_users.html
```

Or open it directly:
```bash
open /Users/armandybollozos/Desktop/startupmac/backend/admin_manage_users.html
```

**Features:**
- ✅ View all users with photos
- ✅ Delete users with one click
- ✅ Automatic file system cleanup
- ✅ Real-time statistics
- ✅ Direct link to phpMyAdmin

---

### **Method 2: phpMyAdmin (Database Direct)**

1. **Open XAMPP** and start MySQL
2. Open **phpMyAdmin**: http://localhost/phpmyadmin/
3. Select `face_recognition` database
4. Click on `users` table

**To delete a user:**
1. Find the user in the table
2. Check the checkbox next to their row
3. Click **Delete** at the bottom
4. **Important:** After deleting in phpMyAdmin, run the sync:
   ```bash
   curl http://localhost:8000/sync_file_system
   ```

---

### **Method 3: API Endpoints (Advanced)**

#### **Delete a user:**
```bash
# By ID number
curl -X DELETE "http://localhost:8000/delete_user/57003876163"

# By name
curl -X DELETE "http://localhost:8000/delete_user/mandoy"

# By RFID
curl -X DELETE "http://localhost:8000/delete_user/7FC916E7"
```

#### **Sync file system:**
```bash
curl http://localhost:8000/sync_file_system
```

#### **Get all users:**
```bash
curl http://localhost:8000/get_users
```

---

## 🔄 **How Centralized Management Works**

### **When you delete a user from the database, it automatically:**
1. ✅ Deletes the user record from MySQL
2. ✅ Deletes all attendance logs
3. ✅ Deletes all failed scan records
4. ✅ Deletes the user's photo folder (`backend/database/[name]`)
5. ✅ Deletes the user's image (`static/images/[name].jpg`)
6. ✅ Rebuilds the face recognition database

### **File System Sync:**
The `/sync_file_system` endpoint:
- 🗑️ **Removes orphaned folders** (folders without database entry)
- 📋 **Reports missing folders** (database entries without folders)
- 🔄 **Rebuilds face database** after cleanup

---

## 🎯 **Recommended Workflow**

### **To Delete Users:**
1. **Open the admin panel** (Method 1 - easiest)
2. Click **🗑️ Delete** next to the user
3. Confirm the deletion
4. **Done!** Everything is cleaned up automatically

### **To Check for Orphaned Files:**
1. Open the admin panel
2. Click **🗂️ Sync File System**
3. Review the results
4. Orphaned folders are deleted automatically

### **To Bulk Edit in Database:**
1. Use **phpMyAdmin** for complex operations
2. After editing, click **🗂️ Sync File System** in the admin panel
3. This ensures files match the database

---

## 📋 **Current System Status**

**Database:** `face_recognition` on MySQL (XAMPP)
- **Host:** localhost:3306
- **User:** root
- **Password:** (empty)

**Tables:**
- `users` - All registered users
- `departments` - User departments
- `attendance_logs` - Check-in/out records
- `failed_scans` - Failed recognition attempts
- `admins` - Admin login credentials
- `system_config` - Retention settings

**File Locations:**
- User photos: `backend/database/[full_name]/[full_name].jpg`
- Static images: `backend/static/images/[full_name].jpg`
- Face embeddings: Built in memory, rebuilt on changes

---

## ⚠️ **Important Notes**

### **Before Deleting Users:**
- ⚠️ **Deletion is permanent** - cannot be undone
- ⚠️ All attendance history will be lost
- ⚠️ User must re-register with new photo if added back

### **Best Practices:**
1. **Export attendance logs** before deleting long-term users
2. **Run sync regularly** to keep file system clean
3. **Backup database** before bulk deletions
4. **Use the admin panel** for safest deletions

---

## 🚀 **Quick Commands**

### **Start All Services:**
```bash
# Backend
cd /Users/armandybollozos/Desktop/startupmac/backend
source ../venv/bin/activate
uvicorn main:app --host 0.0.0.0 --port 8000 --reload &

# Frontend
cd /Users/armandybollozos/Desktop/startupmac/frontend
npm start &
```

### **Open Admin Panel:**
```bash
open /Users/armandybollozos/Desktop/startupmac/backend/admin_manage_users.html
```

### **Sync File System:**
```bash
curl http://localhost:8000/sync_file_system | python3 -m json.tool
```

### **Check Services:**
```bash
# Backend
curl http://localhost:8000/connection_test

# Frontend
curl http://localhost:3000
```

---

## 📞 **Need Help?**

**Backend logs:**
```bash
tail -f /tmp/backend_direct.log
```

**Check running services:**
```bash
lsof -i:8000  # Backend
lsof -i:3000  # Frontend
```

**Database connection:**
```bash
mysql -u root -p face_recognition  # Password: (empty, just press Enter)
```

---

## ✅ **All Done!**

Your system is now fully integrated:
- ✅ Database is the single source of truth
- ✅ File system automatically syncs
- ✅ Easy web interface for management
- ✅ API endpoints for automation
- ✅ No more orphaned files!

**Next Steps:**
1. Open the admin panel: `admin_manage_users.html`
2. Register new users through the main dashboard
3. Manage/delete users through the admin panel
4. Everything stays in sync automatically!

🎉 **Happy managing!**

