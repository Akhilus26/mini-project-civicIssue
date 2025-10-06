# Smart Civic Issue Tracker with Crowd Verification

A comprehensive web-based civic engagement platform built with Django, designed to streamline the reporting and resolution of civic issues through community collaboration and intelligent priority management.

## Features

### Core Functionality
- **Issue Reporting**: Citizens can report civic issues with descriptions, photos, and geolocation
- **Crowd Verification**: Community voting system to validate and prioritize issues
- **Credit Score System**: User credibility tracking to combat spam and promote quality reporting
- **Priority Queue**: Intelligent issue ranking based on votes, user credibility, and severity
- **Administrative Dashboard**: Tools for local authorities to manage and respond to issues efficiently

### Issue Categories
- Potholes and road surface damage
- Drainage and flooding issues  
- Waste management problems
- Stray animal control
- Street lighting issues
- Traffic signal malfunctions
- Public transportation concerns
- Parks and recreation maintenance

### User Features
- User authentication and profile management
- Credit score tracking and history
- Personal issue reporting dashboard
- Voting on community issues
- Comment system for collaboration

### Administrative Features
- Priority-based issue queue
- User and content moderation
- Statistical reporting and analytics
- Issue status management
- Category management with priority multipliers

## Technology Stack

- **Backend**: Django 5.0 (Python)
- **Frontend**: HTML5, CSS3, JavaScript, Bootstrap 5
- **Database**: SQLite (development) / PostgreSQL (production ready)
- **Media Handling**: Django's file handling with Pillow for image processing
- **Authentication**: Django's built-in user authentication
- **UI Framework**: Bootstrap 5 with Font Awesome icons

## Installation and Setup

### Prerequisites
- Python 3.8 or higher
- pip (Python package installer)

### Installation Steps

1. **Clone or download the project**
   `ash
   cd civic_tracker_project
   `

2. **Install dependencies**
   `ash
   pip install -r requirements.txt
   `

3. **Apply database migrations**
   `ash
   python manage.py migrate
   `

4. **Create sample data** (optional)
   `ash
   python populate_data.py
   `

5. **Run the development server**
   `ash
   python manage.py runserver
   `

6. **Access the application**
   - Open your browser and navigate to http://localhost:8000
   - Admin panel: http://localhost:8000/admin

### Default Login Credentials
- **Admin User**: admin / admin123
- **Sample Citizens**: citizen1 / pass123, citizen2 / pass123

## Project Structure

`
civic_tracker/
 civic_tracker/          # Main project settings
    settings.py         # Django configuration
    urls.py            # URL routing
    wsgi.py            # WSGI configuration
 issues/                # Main application
    models.py          # Database models
    views.py           # View logic
    forms.py           # Form definitions
    admin.py           # Admin configuration
    urls.py            # App-specific URLs
 templates/             # HTML templates
    base.html          # Base template
    issues/            # Issue-specific templates
 static/               # Static files (CSS, JS, images)
 media/                # User-uploaded files
 requirements.txt      # Python dependencies
`

## Database Schema

### Core Models

**User Profile**
- Extends Django's User model
- Credit score tracking (0-1000)
- Phone number and address
- Verification status

**Issue**
- Title, description, and category
- Severity levels (low, medium, high, critical)
- Status tracking (open, in_progress, resolved, closed, spam)
- Geolocation (latitude, longitude, address)
- Photo uploads
- Vote counting and priority scoring

**Issue Category**
- Name and description
- Priority multiplier for scoring algorithm

**Vote**
- User voting on issues (upvote/downvote)
- Prevents duplicate voting per user per issue

**Comment**
- User comments on issues
- Threaded discussion support

**Credit Score History**
- Tracks all credit score changes
- Links to related issues and actions

## Credit Score System

### Earning Points
- Report new issue: +10 points
- Receive upvote on your issue: +5 points
- Vote on others' issues: +1 point

### Losing Points
- Receive downvote on your issue: -2 points
- Issue marked as spam: -20 points

### Impact on Priority
Credit scores directly influence issue priority calculations, ensuring that reports from trusted community members receive appropriate attention.

## Priority Calculation Algorithm

`python
priority_score = vote_count * (credit_score/100) * severity_multiplier * category_multiplier
`

Where:
- ote_count: Net upvotes minus downvotes
- credit_score: Reporter's current credit score
- severity_multiplier: 1 (low), 2 (medium), 3 (high), 5 (critical)
- category_multiplier: Configurable per category

## API and Extensibility

The application is designed with extensibility in mind:
- RESTful URL patterns
- Modular app structure
- Customizable priority algorithms
- Easy integration with external mapping services
- Webhook-ready for notifications

## Security Features

- CSRF protection on all forms
- User authentication required for sensitive actions
- File upload validation and security
- SQL injection protection through Django ORM
- XSS protection with template auto-escaping

## Contributing

### Adding New Features
1. Create new models in issues/models.py
2. Add corresponding views in issues/views.py
3. Create forms in issues/forms.py
4. Add URL patterns in issues/urls.py
5. Create templates in 	emplates/issues/

### Customization Options
- **Categories**: Add new issue categories through admin panel
- **Priority Algorithm**: Modify calculate_priority_score() method
- **Credit System**: Adjust point values in views
- **UI Theme**: Customize Bootstrap variables and CSS

## Deployment Considerations

### Production Setup
- Use PostgreSQL or MySQL for database
- Configure static file serving (whitenoise or CDN)
- Set up media file storage (AWS S3 or similar)
- Use environment variables for sensitive settings
- Configure proper logging and monitoring

### Environment Variables
`ash
SECRET_KEY=your-secret-key
DEBUG=False
DATABASE_URL=postgresql://...
ALLOWED_HOSTS=yourdomain.com
`

## Future Enhancements

### Planned Features
- Mobile app development
- Real-time notifications
- Integration with government databases
- Advanced analytics dashboard
- Multi-language support
- SMS/Email notifications
- API for third-party integrations

### Integration Possibilities
- Google Maps API for enhanced geolocation
- Social media sharing
- Government ticketing systems
- IoT sensor data integration
- Machine learning for spam detection

## License

This project is open source and available under the MIT License.

## Support

For technical support or questions about the Smart Civic Issue Tracker, please refer to the documentation or contact the development team.

---

**Smart Civic Issue Tracker** - Empowering communities through technology and civic engagement.
