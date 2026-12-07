# Django Authentication System

This Django backend now includes a complete authentication system using Django's built-in User model with a custom UserProfile extension for user groups.

## Features

- **User Registration**: Create new user accounts
- **User Login/Logout**: Session-based authentication
- **User Groups**: Two user groups - `guest` and `normal_user`
- **Access Control**: Different functionality for different user groups
- **MySQL Database**: Uses your existing MySQL database instead of SQLite

## User Groups

1. **Guest Users** (`guest`):
   - Can access chat functions (both SQL and RAG)
   - Get shorter/limited responses
   - Cannot upload files or access certain features

2. **Normal Users** (`normal_user`):
   - Can access all features
   - Get full responses from chat functions
   - Can upload files and access all endpoints

## Setup Instructions

### 1. Run the Setup Script

```bash
cd django_webserver
python setup_auth.py
```

This will:
- Run database migrations to create the UserProfile table
- Create a superuser (admin/admin123)
- Create example users for testing

### 2. Start the Django Server

```bash
python manage.py runserver
```

## API Endpoints

### Authentication Endpoints

#### Register User
```http
POST /register
Content-Type: application/json

{
    "username": "newuser",
    "email": "user@example.com",
    "password": "password123",
    "password_confirm": "password123",
    "user_group": "normal_user"
}
```

#### Login User
```http
POST /login
Content-Type: application/json

{
    "username": "newuser",
    "password": "password123"
}
```

#### Logout User
```http
POST /logout
```
*Requires authentication*

#### Check Auth Status
```http
GET /auth-status
```
*Requires authentication*

### Chat and RAG Endpoints

#### Chat Function (Available to both guests and users)
```http
POST /chat_func
Content-Type: application/json

{
    "question": "Your question here",
    "rag": true,
    "sql": false
}
```

**Response differences:**
- **Guest users**: Get shorter responses (truncated to 200 characters with registration prompt)
- **Normal users**: Get full responses

#### Get SQL Form Data (Available to both guests and users)
```http
GET /get_sql_form_data?sql_uuid=your_uuid
```

#### Get News Result (Available to both guests and users)
```http
GET /get_news_result
```

### Protected Endpoints (Authenticated Users Only)

#### Upload RAG File
```http
POST /rag_file_upload
Content-Type: multipart/form-data

file: [file]
file_name: "document.pdf"
```

#### Check File Status
```http
GET /check_file_status
Content-Type: application/json

{
    "file_uuid": "your_file_uuid"
}
```

#### Process News
```http
POST /process_news
Content-Type: application/json

{
    "news_list": [
        {
            "title": "News Title",
            "url": "https://example.com/news",
            "content": "News content..."
        }
    ]
}
```

## How User Group Access Control Works

### 1. Guest Users (Anonymous)
- Can access: `chat_func`, `get_sql_form_data`, `get_news_result`
- Cannot access: `rag_file_upload`, `check_file_status`, `process_news`
- Get limited responses from chat functions

### 2. Normal Users (Authenticated)
- Can access: All endpoints
- Get full responses from chat functions
- Can upload files and access all features

## Implementation Details

### User Group Detection
The system uses the `get_user_group(request)` helper function:
```python
def get_user_group(request):
    """Get user group from request - returns 'guest' for anonymous users"""
    if request.user.is_authenticated:
        return request.user.userprofile.user_group
    return 'guest'
```

### Response Modification
The `modify_response_for_user_group()` function handles response differences:
```python
def modify_response_for_user_group(response_text, user_group):
    if user_group == 'guest':
        # TODO: Implement your logic here to shorten the response
        if len(response_text) > 200:
            response_text = response_text[:200] + "...\n\n[Register for full access to get complete responses]"
    return response_text
```

## Database Schema

The system uses Django's built-in User model with a custom UserProfile:

```python
class UserProfile(models.Model):
    USER_GROUPS = [
        ('guest', 'Guest'),
        ('normal_user', 'Normal User'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    user_group = models.CharField(max_length=20, choices=USER_GROUPS, default='guest')
```

## Testing the System

### 1. Test as Guest (Anonymous User)
```bash
# Test chat function without authentication
curl -X POST http://localhost:8000/chat_func \
  -H "Content-Type: application/json" \
  -d '{"question": "What is AI?", "rag": false, "sql": false}'
```

### 2. Test as Authenticated User
```bash
# First, register a user
curl -X POST http://localhost:8000/register \
  -H "Content-Type: application/json" \
  -d '{"username": "testuser", "email": "test@example.com", "password": "test123", "password_confirm": "test123", "user_group": "normal_user"}'

# Then login
curl -X POST http://localhost:8000/login \
  -H "Content-Type: application/json" \
  -d '{"username": "testuser", "password": "test123"}'

# Use the session cookie for subsequent requests
curl -X POST http://localhost:8000/chat_func \
  -H "Content-Type: application/json" \
  -b "sessionid=your_session_id" \
  -d '{"question": "What is AI?", "rag": false, "sql": false}'
```

## Customization

### Modifying Response Length for Guest Users
Edit the `modify_response_for_user_group()` function in `views.py` to implement your specific logic for shortening responses.

### Adding New User Groups
1. Add new choices to `UserProfile.USER_GROUPS` in `models.py`
2. Update the `get_user_group()` function if needed
3. Add group-specific logic in your views

### Adding New Protected Endpoints
Use the `@permission_classes([IsAuthenticated])` decorator:
```python
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def your_protected_function(request):
    # Your code here
    pass
```

## Security Notes

- Passwords are hashed using Django's built-in password hashing
- Sessions are managed by Django's session framework
- CSRF protection is enabled by default
- All sensitive endpoints require authentication
- User groups are enforced at the view level 