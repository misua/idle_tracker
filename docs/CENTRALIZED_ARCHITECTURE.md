# Centralized Multi-Workstation Architecture

## Overview

This document describes the architecture for centralized monitoring of multiple workstations, where each workstation runs `idle_tracker.py` and reports to a central server with PostgreSQL database.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        Central Server                            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │  FastAPI     │  │ PostgreSQL   │  │ Web Dashboard│          │
│  │  API Server  │──│   Database   │──│   (Svelte)   │          │
│  │  Port 8000   │  │   Port 5432  │  │  Port 3000   │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
│         │                                      │                 │
│         │          ┌──────────────┐           │                 │
│         └──────────│  Screenshot  │───────────┘                 │
│                    │   Storage    │                             │
│                    └──────────────┘                             │
└─────────────────────────────────────────────────────────────────┘
         ▲                    ▲                    ▲
         │                    │                    │
    HTTP POST            HTTP POST            HTTP POST
         │                    │                    │
┌────────┴────────┐  ┌────────┴────────┐  ┌────────┴────────┐
│  Workstation A  │  │  Workstation B  │  │  Workstation C  │
│                 │  │                 │  │                 │
│ idle_tracker.py │  │ idle_tracker.py │  │ idle_tracker.py │
│ screenshots/    │  │ screenshots/    │  │ screenshots/    │
│ (local backup)  │  │ (local backup)  │  │ (local backup)  │
└─────────────────┘  └─────────────────┘  └─────────────────┘
```

## Key Design Decisions

### Hybrid Approach
- **Local HTML generation continues** - Each workstation still generates `idle_report.html` for local/offline viewing
- **Central reporting is optional** - Works standalone or with central server
- **Graceful degradation** - If central server is down, continues tracking locally

### Why Keep Local HTML?
1. **Backup/Redundancy** - Data not lost if server is down
2. **Offline viewing** - Users can check their own stats without network
3. **Privacy** - Users can run without central server if desired
4. **Debugging** - Local HTML helps troubleshoot issues

## Database Schema (PostgreSQL)

### Tables

#### 1. workstations
```sql
CREATE TABLE workstations (
    id SERIAL PRIMARY KEY,
    hostname VARCHAR(255) NOT NULL,
    ip_address INET,
    os_type VARCHAR(50),
    last_seen TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(hostname)
);
```

#### 2. users
```sql
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(255) NOT NULL,
    full_name VARCHAR(255),
    email VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(username)
);
```

#### 3. idle_sessions
```sql
CREATE TABLE idle_sessions (
    id SERIAL PRIMARY KEY,
    workstation_id INTEGER REFERENCES workstations(id),
    user_id INTEGER REFERENCES users(id),
    session_id VARCHAR(255) UNIQUE NOT NULL,
    start_time TIMESTAMP NOT NULL,
    end_time TIMESTAMP,
    duration_seconds INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_workstation_user ON idle_sessions(workstation_id, user_id);
CREATE INDEX idx_start_time ON idle_sessions(start_time);
```

#### 4. screenshots
```sql
CREATE TABLE screenshots (
    id SERIAL PRIMARY KEY,
    idle_session_id INTEGER REFERENCES idle_sessions(id) ON DELETE CASCADE,
    filename VARCHAR(255) NOT NULL,
    file_path TEXT NOT NULL,
    captured_at TIMESTAMP NOT NULL,
    file_size_bytes BIGINT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_session ON screenshots(idle_session_id);
CREATE INDEX idx_captured_at ON screenshots(captured_at);
```

## API Endpoints

### Client Endpoints (called by idle_tracker.py)

#### 1. Register Workstation
```http
POST /api/v1/workstations/register
Content-Type: application/json
Authorization: Bearer {API_KEY}

Request Body:
{
    "hostname": "DESKTOP-ABC123",
    "ip_address": "192.168.1.100",
    "os_type": "Linux",
    "username": "john_doe"
}

Response:
{
    "workstation_id": 1,
    "user_id": 5,
    "message": "Workstation registered successfully"
}
```

#### 2. Report Idle Session
```http
POST /api/v1/sessions
Content-Type: application/json
Authorization: Bearer {API_KEY}

Request Body:
{
    "workstation_id": 1,
    "user_id": 5,
    "session_id": "20251001_163045",
    "start_time": "2025-10-01T16:30:45Z",
    "end_time": "2025-10-01T16:35:20Z",
    "duration_seconds": 275
}

Response:
{
    "session_id": 123,
    "message": "Session recorded successfully"
}
```

#### 3. Upload Screenshot
```http
POST /api/v1/sessions/{session_id}/screenshots
Content-Type: multipart/form-data
Authorization: Bearer {API_KEY}

Form Data:
- file: (binary image data)
- captured_at: "2025-10-01T16:30:45Z"
- filename: "20251001_163045.png"

Response:
{
    "screenshot_id": 456,
    "file_path": "/screenshots/john_doe/session_20251001_163045/20251001_163045.png",
    "message": "Screenshot uploaded successfully"
}
```

#### 4. Heartbeat
```http
POST /api/v1/heartbeat
Content-Type: application/json
Authorization: Bearer {API_KEY}

Request Body:
{
    "workstation_id": 1,
    "timestamp": "2025-10-01T16:40:00Z"
}

Response:
{
    "status": "ok",
    "server_time": "2025-10-01T16:40:01Z"
}
```

### Dashboard Endpoints (called by web UI)

#### 5. List Workstations
```http
GET /api/v1/workstations
Authorization: Bearer {API_KEY}

Response:
{
    "workstations": [
        {
            "id": 1,
            "hostname": "DESKTOP-ABC123",
            "ip_address": "192.168.1.100",
            "os_type": "Linux",
            "last_seen": "2025-10-01T16:40:00Z",
            "status": "online"
        }
    ]
}
```

#### 6. List Users
```http
GET /api/v1/users
Authorization: Bearer {API_KEY}

Response:
{
    "users": [
        {
            "id": 5,
            "username": "john_doe",
            "full_name": "John Doe",
            "total_sessions": 145
        }
    ]
}
```

#### 7. Query Sessions
```http
GET /api/v1/sessions?workstation_id=1&user_id=5&date=2025-10-01
Authorization: Bearer {API_KEY}

Response:
{
    "sessions": [
        {
            "id": 123,
            "session_id": "20251001_163045",
            "workstation": "DESKTOP-ABC123",
            "username": "john_doe",
            "start_time": "2025-10-01T16:30:45Z",
            "end_time": "2025-10-01T16:35:20Z",
            "duration_seconds": 275,
            "screenshot_count": 14
        }
    ],
    "total": 1
}
```

#### 8. Get Session Screenshots
```http
GET /api/v1/sessions/{session_id}/screenshots
Authorization: Bearer {API_KEY}

Response:
{
    "screenshots": [
        {
            "id": 456,
            "filename": "20251001_163045.png",
            "captured_at": "2025-10-01T16:30:45Z",
            "file_size_bytes": 245678,
            "url": "/api/v1/screenshots/456"
        }
    ]
}
```

#### 9. Download Screenshot
```http
GET /api/v1/screenshots/{screenshot_id}
Authorization: Bearer {API_KEY}

Response: Binary image data
Content-Type: image/png
```

#### 10. Dashboard Summary Stats
```http
GET /api/v1/stats/summary
Authorization: Bearer {API_KEY}

Response:
{
    "total_workstations": 15,
    "online_workstations": 12,
    "total_users": 25,
    "total_sessions_today": 145,
    "total_screenshots_today": 2890,
    "avg_idle_time_today": 3600,
    "top_idle_users": [
        {"username": "john_doe", "idle_seconds": 7200}
    ]
}
```

## How idle_tracker.py Works with Central Server

### Configuration
```python
# Environment variables or config file
CENTRAL_SERVER_URL = "http://central-server:8000"
CENTRAL_SERVER_API_KEY = "sk_live_abc123xyz789"
ENABLE_CENTRAL_REPORTING = True
RETRY_QUEUE_MAX_SIZE = 1000
HEARTBEAT_INTERVAL = 300  # 5 minutes
```

### Modified Workflow

#### 1. Startup
```python
def __init__(self):
    # Existing initialization...
    
    # New: Central server setup
    if os.getenv('ENABLE_CENTRAL_REPORTING', 'false').lower() == 'true':
        self.central_client = CentralServerClient(
            url=os.getenv('CENTRAL_SERVER_URL'),
            api_key=os.getenv('CENTRAL_SERVER_API_KEY')
        )
        # Register workstation
        self.workstation_id, self.user_id = self.central_client.register()
        # Start heartbeat thread
        self.start_heartbeat_thread()
    else:
        self.central_client = None
```

#### 2. During Idle Session
```python
def monitor_idle_time(self):
    while self.running:
        current_idle = self.get_idle_time()
        
        if current_idle >= self.idle_threshold:
            if self.current_idle_start is None:
                # Idle session started
                self.current_idle_start = datetime.now()
                self.current_session_id = self.generate_session_id()
                
                # Start screenshot capture thread (existing)
                self.start_screenshot_capture()
        else:
            if self.current_idle_start is not None:
                # Idle session ended
                session_data = self.create_session_record()
                
                # Save locally (existing)
                self.idle_records.append(session_data)
                self.generate_html('idle_report.html')
                
                # NEW: Send to central server
                if self.central_client:
                    self.central_client.report_session(session_data)
```

#### 3. Screenshot Capture
```python
def capture_screenshot_continuous(self):
    while self.capturing_screenshots:
        screenshot_path = self.capture_screenshot()
        
        if screenshot_path:
            # Save locally (existing)
            self.current_screenshots.append(screenshot_path)
            
            # NEW: Upload to central server
            if self.central_client:
                self.central_client.upload_screenshot(
                    session_id=self.current_session_id,
                    file_path=screenshot_path,
                    captured_at=datetime.now()
                )
        
        time.sleep(self.screenshot_interval)
```

#### 4. Retry Queue (Network Resilience)
```python
class CentralServerClient:
    def __init__(self, url, api_key):
        self.url = url
        self.api_key = api_key
        self.retry_queue = []
        
    def report_session(self, session_data):
        try:
            response = requests.post(
                f"{self.url}/api/v1/sessions",
                json=session_data,
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=10
            )
            response.raise_for_status()
        except Exception as e:
            # Queue for retry
            self.retry_queue.append(('session', session_data))
            print(f"Failed to report session, queued for retry: {e}")
    
    def process_retry_queue(self):
        # Called periodically to retry failed requests
        while self.retry_queue:
            item_type, data = self.retry_queue[0]
            try:
                if item_type == 'session':
                    self.report_session(data)
                elif item_type == 'screenshot':
                    self.upload_screenshot(**data)
                self.retry_queue.pop(0)
            except:
                break  # Stop if still failing
```

## Technology Stack

### Central Server

**Backend API:**
- **FastAPI** - Modern Python web framework with async support
- **SQLAlchemy** - ORM for PostgreSQL
- **Pydantic** - Data validation and serialization
- **Alembic** - Database migrations
- **python-multipart** - File upload handling
- **uvicorn** - ASGI server

**Database:**
- **PostgreSQL 15+** - Reliable, scalable RDBMS with JSON support

**Frontend Dashboard:**
- **SvelteKit** - Full-stack Svelte framework with SSR
- **Svelte 4** - Reactive UI framework (lightweight, fast)
- **Chart.js** - Data visualization
- **TailwindCSS** - Utility-first CSS (matches existing dashboard style)
- **Axios** - HTTP client for API calls
- **date-fns** - Date manipulation

**Deployment:**
- **Docker & Docker Compose** - Containerization
- **Nginx** - Reverse proxy and static file serving
- **Let's Encrypt** - SSL certificates (production)

### Client (idle_tracker.py)

**New Dependencies:**
- **requests** - HTTP client for API calls
- **urllib3** - Connection pooling

## Project Structure

```
idle-tracker-central/
├── api/                          # FastAPI backend
│   ├── main.py                   # FastAPI app entry point
│   ├── config.py                 # Configuration settings
│   ├── database.py               # Database connection
│   ├── models.py                 # SQLAlchemy models
│   ├── schemas.py                # Pydantic schemas
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── workstations.py       # Workstation endpoints
│   │   ├── sessions.py           # Session endpoints
│   │   ├── screenshots.py        # Screenshot endpoints
│   │   └── stats.py              # Statistics endpoints
│   ├── services/
│   │   ├── __init__.py
│   │   ├── workstation_service.py
│   │   ├── session_service.py
│   │   └── screenshot_service.py
│   ├── middleware/
│   │   ├── __init__.py
│   │   └── auth.py               # API key authentication
│   └── requirements.txt
│
├── web/                          # SvelteKit frontend
│   ├── src/
│   │   ├── routes/
│   │   │   ├── +page.svelte      # Dashboard home
│   │   │   ├── +layout.svelte    # App layout
│   │   │   ├── workstations/
│   │   │   │   └── +page.svelte  # Workstations list
│   │   │   ├── users/
│   │   │   │   └── +page.svelte  # Users list
│   │   │   ├── sessions/
│   │   │   │   ├── +page.svelte  # Sessions list
│   │   │   │   └── [id]/
│   │   │   │       └── +page.svelte  # Session detail
│   │   │   └── gallery/
│   │   │       └── [sessionId]/
│   │   │           └── +page.svelte  # Screenshot gallery
│   │   ├── lib/
│   │   │   ├── components/
│   │   │   │   ├── MetricCard.svelte
│   │   │   │   ├── WorkstationCard.svelte
│   │   │   │   ├── SessionTable.svelte
│   │   │   │   ├── ScreenshotGrid.svelte
│   │   │   │   └── Chart.svelte
│   │   │   ├── stores/
│   │   │   │   ├── workstations.js
│   │   │   │   ├── sessions.js
│   │   │   │   └── stats.js
│   │   │   └── api/
│   │   │       └── client.js     # API client
│   │   ├── app.html
│   │   └── app.css
│   ├── static/
│   ├── package.json
│   ├── svelte.config.js
│   ├── vite.config.js
│   └── tailwind.config.js
│
├── migrations/                   # Alembic migrations
│   ├── versions/
│   └── env.py
│
├── docker-compose.yml
├── Dockerfile.api
├── Dockerfile.web
├── .env.example
└── README.md
```

## Implementation Phases

### Phase 1: Database & API Foundation (Week 1-2)
- [ ] Set up PostgreSQL schema with migrations
- [ ] Create FastAPI project structure
- [ ] Implement core endpoints (register, sessions, screenshots)
- [ ] Add API key authentication middleware
- [ ] Write API tests with pytest
- [ ] Docker Compose setup for development
- [ ] OpenAPI/Swagger documentation

### Phase 2: Client Integration (Week 3)
- [ ] Add CentralServerClient class to idle_tracker.py
- [ ] Implement retry queue mechanism with SQLite cache
- [ ] Add configuration options via environment variables
- [ ] Test with local server
- [ ] Ensure local HTML generation continues
- [ ] Add logging for debugging

### Phase 3: Central Dashboard (Week 4-5)
- [ ] Set up SvelteKit project with TailwindCSS
- [ ] Build dashboard home with summary stats
- [ ] Implement workstation list view with status indicators
- [ ] Create session history with filtering and search
- [ ] Build screenshot gallery with lightbox
- [ ] Add real-time updates with polling/SSE
- [ ] Implement responsive design for mobile
- [ ] Add data export features (CSV, JSON)

### Phase 4: Deployment & Documentation (Week 6)
- [ ] Production Docker Compose configuration
- [ ] Nginx reverse proxy with SSL
- [ ] Environment variable management
- [ ] Backup and restore procedures
- [ ] Write deployment guide
- [ ] Create API documentation
- [ ] Migration guide for existing users
- [ ] Performance testing and optimization

## Configuration Examples

### Workstation (idle_tracker.py)
```bash
# .env file
CENTRAL_SERVER_URL=https://idle-tracker.company.com
CENTRAL_SERVER_API_KEY=sk_live_abc123xyz789
ENABLE_CENTRAL_REPORTING=true
RETRY_QUEUE_MAX_SIZE=1000
HEARTBEAT_INTERVAL=300
```

### Central Server (docker-compose.yml)
```yaml
version: '3.8'

services:
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: idle_tracker
      POSTGRES_USER: idle_user
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U idle_user"]
      interval: 10s
      timeout: 5s
      retries: 5

  api:
    build:
      context: ./api
      dockerfile: Dockerfile
    environment:
      DATABASE_URL: postgresql://idle_user:${POSTGRES_PASSWORD}@postgres:5432/idle_tracker
      API_KEY_SECRET: ${API_KEY_SECRET}
      SCREENSHOT_STORAGE_PATH: /app/screenshots
    volumes:
      - screenshots:/app/screenshots
    ports:
      - "8000:8000"
    depends_on:
      postgres:
        condition: service_healthy
    restart: unless-stopped

  web:
    build:
      context: ./web
      dockerfile: Dockerfile
    environment:
      PUBLIC_API_URL: http://api:8000
    ports:
      - "3000:3000"
    depends_on:
      - api
    restart: unless-stopped

  nginx:
    image: nginx:alpine
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./ssl:/etc/nginx/ssl:ro
    ports:
      - "80:80"
      - "443:443"
    depends_on:
      - api
      - web
    restart: unless-stopped

volumes:
  postgres_data:
  screenshots:
```

## Security Considerations

1. **API Key Authentication** - Each workstation has unique API key
2. **HTTPS Required** - All communication encrypted in production
3. **Rate Limiting** - Prevent abuse of API endpoints (slowapi)
4. **Input Validation** - Pydantic schemas validate all inputs
5. **SQL Injection Protection** - SQLAlchemy ORM prevents SQL injection
6. **File Upload Validation** - Verify image types, sizes, and sanitize filenames
7. **Access Control** - Role-based access (admin, user)
8. **CORS Configuration** - Restrict origins in production
9. **Secrets Management** - Use environment variables, never commit secrets
10. **Database Backups** - Automated daily backups

## Svelte Dashboard Features

### Why Svelte?
- **Lightweight** - Smaller bundle size than React/Vue
- **Fast** - Compiles to vanilla JS, no virtual DOM overhead
- **Simple** - Less boilerplate, easier to learn
- **Reactive** - Built-in reactivity without hooks
- **SvelteKit** - Full-stack framework with SSR, routing, API routes

### Dashboard Components

#### 1. Dashboard Home (`src/routes/+page.svelte`)
```svelte
<script>
  import { onMount } from 'svelte';
  import MetricCard from '$lib/components/MetricCard.svelte';
  import Chart from '$lib/components/Chart.svelte';
  import { getStats } from '$lib/api/client';
  
  let stats = {};
  
  onMount(async () => {
    stats = await getStats();
  });
</script>

<div class="dashboard">
  <h1>Idle Time Tracker Dashboard</h1>
  
  <div class="metrics-grid">
    <MetricCard title="Total Workstations" value={stats.total_workstations} />
    <MetricCard title="Online Now" value={stats.online_workstations} color="green" />
    <MetricCard title="Total Users" value={stats.total_users} />
    <MetricCard title="Sessions Today" value={stats.total_sessions_today} />
  </div>
  
  <Chart data={stats.chart_data} />
</div>
```

#### 2. Screenshot Gallery (`src/routes/gallery/[sessionId]/+page.svelte`)
```svelte
<script>
  import { page } from '$app/stores';
  import { getSessionScreenshots } from '$lib/api/client';
  import ScreenshotGrid from '$lib/components/ScreenshotGrid.svelte';
  
  let sessionId = $page.params.sessionId;
  let screenshots = [];
  let selectedIndex = null;
  
  $: loadScreenshots(sessionId);
  
  async function loadScreenshots(id) {
    screenshots = await getSessionScreenshots(id);
  }
</script>

<div class="gallery">
  <h2>Session Screenshots</h2>
  <ScreenshotGrid {screenshots} on:select={(e) => selectedIndex = e.detail} />
  
  {#if selectedIndex !== null}
    <Lightbox screenshot={screenshots[selectedIndex]} on:close={() => selectedIndex = null} />
  {/if}
</div>
```

### Svelte Stores for State Management
```javascript
// src/lib/stores/workstations.js
import { writable } from 'svelte/store';

export const workstations = writable([]);
export const selectedWorkstation = writable(null);

export async function loadWorkstations() {
  const response = await fetch('/api/v1/workstations');
  const data = await response.json();
  workstations.set(data.workstations);
}
```

## Benefits of This Architecture

1. **Centralized Monitoring** - View all workstations in one dashboard
2. **Historical Data** - PostgreSQL stores long-term data with efficient querying
3. **Scalability** - Can handle hundreds of workstations
4. **Reliability** - Retry queue ensures no data loss during network issues
5. **Flexibility** - Works with or without central server
6. **Privacy** - Local HTML backup gives users control
7. **Performance** - Svelte's lightweight nature ensures fast dashboard
8. **Modern UI** - SvelteKit provides excellent developer experience

## Next Steps

1. ✅ Review and approve this architecture
2. Set up development environment
3. Begin Phase 1 implementation (Database & API)
4. Create GitHub repository for central server
5. Update idle_tracker.py with client integration
6. Build Svelte dashboard
7. Deploy to staging environment
8. User acceptance testing
9. Production deployment

---

**Questions or Feedback?**
Please review this architecture and provide feedback before implementation begins.
