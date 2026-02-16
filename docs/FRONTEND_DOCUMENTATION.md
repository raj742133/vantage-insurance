# 🎨 Frontend Documentation - Vantage Insurance Platform

## Table of Contents
1. [Frontend Architecture](#frontend-architecture)
2. [Component Structure](#component-structure)
3. [State Management](#state-management)
4. [Routing & Navigation](#routing--navigation)
5. [UI Components](#ui-components)
6. [API Integration](#api-integration)
7. [Styling System](#styling-system)
8. [Key Features](#key-features)

---

## Frontend Architecture

### Technology Stack
- **Framework**: React 19.2.4
- **Language**: TypeScript 5.8.2
- **Build Tool**: Vite 6.2.0
- **Styling**: Tailwind CSS + Custom Components
- **Animation**: Framer Motion 12.33.0
- **Charts**: Recharts 3.7.0
- **3D Graphics**: Three.js + React Three Fiber

### Project Structure

```
frontend/
├── App.tsx                      # Root component
├── index.tsx                    # Entry point
├── types.ts                     # TypeScript type definitions
├── constants.ts                 # App constants
│
├── views/                       # Page components
│   ├── Dashboard.tsx           # Admin dashboard
│   ├── UserDashboard.tsx       # User portal
│   ├── Claims.tsx              # Claims management
│   ├── Documents.tsx           # Document viewer
│   ├── FraudDetection.tsx      # Fraud analytics
│   └── Settings.tsx            # User settings
│
├── components/                  # Reusable components
│   ├── Branding.tsx            # Logo components
│   ├── Copilot.tsx             # AI chatbot
│   ├── GlobalSearch.tsx        # Search bar
│   ├── UIComponents.tsx        # Base UI primitives
│   ├── ClaimRiskVisualizer.tsx # Risk visualization
│   ├── FraudGraph.tsx          # Graph visualization
│   └── ThreeScene.tsx          # 3D scene renderer
│
├── src/
│   └── api/
│       └── endpoints.ts        # API client functions
│
├── services/
│   └── geminiService.ts        # Gemini AI integration
│
├── backend/                     # TypeScript mock data
│   ├── claims.ts
│   ├── users.ts
│   └── ...
│
└── index.html                   # HTML template
```

---

## Component Structure

### App.tsx - Root Component

```tsx
import React, { useState, useEffect } from 'react';
import { Dashboard } from './views/Dashboard';
import { Claims } from './views/Claims';
import { Copilot } from './components/Copilot';
import { CURRENT_USER } from './constants';

function App() {
  // State management
  const [activeView, setActiveView] = useState<string>('dashboard');
  const [currentUser, setCurrentUser] = useState<User>(CURRENT_USER);
  const [isDarkMode, setIsDarkMode] = useState(true);
  const [sidebarExpanded, setSidebarExpanded] = useState(true);
  const [notifications, setNotifications] = useState<Notification[]>([]);
  
  // Lifecycle effects
  useEffect(() => {
    // Dark mode persistence
    if (isDarkMode) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [isDarkMode]);
  
  // Render logic
  return (
    <div className="min-h-screen bg-gray-50 dark:bg-black">
      <Sidebar />
      <MainContent />
      <Copilot />
    </div>
  );
}
```

### Component Hierarchy

```
App
├── GoogleOAuthProvider
│   └── Authentication Layer
│
├── Sidebar Navigation
│   ├── Logo
│   ├── Nav Items (Dashboard, Claims, Documents, etc.)
│   └── User Menu
│
├── Header
│   ├── Breadcrumbs
│   ├── Global Search
│   ├── Notifications Dropdown
│   └── User Profile
│
├── Main Content Area
│   ├── Dashboard View
│   │   ├── Metric Cards
│   │   ├── Charts (Line, Bar, Area)
│   │   └── Recent Activity
│   │
│   ├── Claims View
│   │   ├── Claims Table
│   │   ├── Filters
│   │   ├── Claim Details Modal
│   │   └── ClaimRiskVisualizer
│   │
│   ├── Documents View
│   │   ├── Document List
│   │   ├── Upload Form
│   │   └── PDF Viewer
│   │
│   ├── Fraud Detection View
│   │   ├── Threat Mitigation Trends (Recharts)
│   │   ├── Alert Categories (BarChart)
│   │   └── Recent Alerts List
│   │
│   └── Settings View
│       ├── Profile Editor
│       ├── 2FA Setup (QR Code)
│       └── Notification Preferences
│
└── Copilot (Fixed Position)
    ├── Chat Interface
    ├── Message History
    └── Input Field
```

---

## State Management

### Local State (useState)

```tsx
// App-level state
const [activeView, setActiveView] = useState<string>('dashboard');
const [currentUser, setCurrentUser] = useState<User>(CURRENT_USER);
const [isDarkMode, setIsDarkMode] = useState(true);
const [notifications, setNotifications] = useState<Notification[]>([]);

// Component-level state (Claims.tsx)
const [claims, setClaims] = useState<Claim[]>([]);
const [selectedClaim, setSelectedClaim] = useState<Claim | null>(null);
const [filters, setFilters] = useState({ status: 'all', type: 'all' });
const [isLoading, setIsLoading] = useState(false);
```

### Derived State (useMemo)

```tsx
// FraudDetection.tsx
const avgRiskScore = useMemo(() => {
  if (claims.length === 0) return 0;
  const total = claims.reduce((sum, c) => sum + (c.risk_score || 0), 0);
  return Math.round(total / claims.length);
}, [claims]);

const flaggedClaimsCount = useMemo(() => {
  return claims.filter(c => c.status === 'Flagged').length;
}, [claims]);
```

### Side Effects (useEffect)

```tsx
// Data fetching
useEffect(() => {
  const loadData = async () => {
    setIsLoading(true);
    try {
      const [alertsData, trendsData, categoriesData] = await Promise.all([
        fetchFraudAlerts(),
        fetchFraudTrends(),
        fetchAlertCategories()
      ]);
      
      setFraudAlerts(alertsData);
      setFraudTrends(trendsData);
      setAlertCategories(categoriesData);
    } catch (error) {
      console.error('Failed to load fraud data:', error);
    } finally {
      setIsLoading(false);
    }
  };
  
  loadData();
}, []);

// Subscribe to notifications
useEffect(() => {
  const interval = setInterval(async () => {
    const notifs = await fetchNotifications();
    setNotifications(notifs);
  }, 30000); // Poll every 30s
  
  return () => clearInterval(interval);
}, []);
```

---

## Routing & Navigation

### View-Based Routing (State-Driven)

```tsx
// App.tsx navigation logic
const navItems: NavItem[] = [
  { 
    id: 'dashboard', 
    label: 'Dashboard', 
    icon: LayoutDashboard,
    adminOnly: true 
  },
  { 
    id: 'claims', 
    label: 'Claims', 
    icon: FileText 
  },
  { 
    id: 'documents', 
    label: 'Documents', 
    icon: Files 
  },
  { 
    id: 'fraud', 
    label: 'Fraud Detection', 
    icon: ShieldAlert,
    adminOnly: true 
  },
  { 
    id: 'settings', 
    label: 'Settings', 
    icon: SettingsIcon 
  }
];

// Conditional rendering based on activeView
{activeView === 'dashboard' && <Dashboard />}
{activeView === 'claims' && <Claims />}
{activeView === 'documents' && <Documents />}
{activeView === 'fraud' && <FraudDetection />}
{activeView === 'settings' && <Settings />}
```

### Navigation Handler

```tsx
const handleNavigation = (view: string) => {
  setActiveView(view);
  setBreadcrumbs([{ label: capitalize(view), path: view }]);
};
```

---

## UI Components

### Base Components (UIComponents.tsx)

#### Card Component
```tsx
export const Card: React.FC<CardProps> = ({ 
  children, 
  className, 
  ...props 
}) => {
  return (
    <div
      className={cn(
        "bg-white dark:bg-[#1C1C1E] rounded-xl shadow-sm",
        "border border-gray-100 dark:border-white/10",
        className
      )}
      {...props}
    >
      {children}
    </div>
  );
};
```

#### Button Component
```tsx
export const Button: React.FC<ButtonProps> = ({ 
  variant = 'primary',
  size = 'md',
  children,
  ...props 
}) => {
  const baseStyles = "rounded-lg font-medium transition-all";
  const variants = {
    primary: "bg-indigo-600 text-white hover:bg-indigo-700",
    secondary: "bg-gray-200 dark:bg-gray-700 text-gray-900 dark:text-white",
    ghost: "bg-transparent hover:bg-gray-100 dark:hover:bg-gray-800"
  };
  const sizes = {
    sm: "px-3 py-1.5 text-sm",
    md: "px-4 py-2 text-base",
    lg: "px-6 py-3 text-lg"
  };
  
  return (
    <button
      className={cn(baseStyles, variants[variant], sizes[size])}
      {...props}
    >
      {children}
    </button>
  );
};
```

#### Badge Component
```tsx
export const Badge: React.FC<BadgeProps> = ({ 
  variant = 'default',
  children 
}) => {
  const variants = {
    success: "bg-green-100 text-green-800 dark:bg-green-900/20 dark:text-green-400",
    warning: "bg-yellow-100 text-yellow-800 dark:bg-yellow-900/20 dark:text-yellow-400",
    danger: "bg-red-100 text-red-800 dark:bg-red-900/20 dark:text-red-400",
    default: "bg-gray-100 text-gray-800 dark:bg-gray-800 dark:text-gray-300"
  };
  
  return (
    <span className={cn("px-2 py-1 rounded-full text-xs font-medium", variants[variant])}>
      {children}
    </span>
  );
};
```

### Advanced Components

#### ClaimRiskVisualizer.tsx
```tsx
export const ClaimRiskVisualizer: React.FC<{ claim: Claim }> = ({ claim }) => {
  const riskPercentage = claim.risk_score;
  const riskColor = 
    riskPercentage < 40 ? '#10B981' :  // Green
    riskPercentage < 60 ? '#F59E0B' :  // Yellow
    '#EF4444';                          // Red
  
  return (
    <div className="relative w-32 h-32">
      <svg viewBox="0 0 100 100">
        <circle
          cx="50" cy="50" r="45"
          fill="none"
          stroke="#E5E7EB"
          strokeWidth="10"
        />
        <circle
          cx="50" cy="50" r="45"
          fill="none"
          stroke={riskColor}
          strokeWidth="10"
          strokeDasharray={`${riskPercentage * 2.83} 283`}
          strokeLinecap="round"
          transform="rotate(-90 50 50)"
        />
      </svg>
      <div className="absolute inset-0 flex items-center justify-center">
        <span className="text-2xl font-bold">{riskPercentage}</span>
      </div>
    </div>
  );
};
```

---

## API Integration

### API Client (endpoints.ts)

```typescript
import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// Axios instance with interceptors
const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json'
  }
});

// Add auth token to requests
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('auth_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle errors globally
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Redirect to login
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// API Functions
export const fetchClaims = async (): Promise<Claim[]> => {
  const response = await apiClient.get('/claims/');
  return response.data;
};

export const createClaim = async (data: ClaimCreate): Promise<Claim> => {
  const response = await apiClient.post('/claims/create', data);
  return response.data;
};

export const analyzeClaim = async (claimId: string): Promise<AIAnalysisResponse> => {
  const response = await apiClient.post('/ai/analyze', { claim_id: claimId });
  return response.data;
};

export const uploadDocument = async (
  file: File,
  claimId: string,
  category: string
): Promise<Document> => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('claim_id', claimId);
  formData.append('category', category);
  
  const response = await apiClient.post('/documents/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });
  return response.data;
};
```

### Usage in Components

```tsx
// Claims.tsx
const loadClaims = async () => {
  setIsLoading(true);
  try {
    const data = await fetchClaims();
    setClaims(data);
  } catch (error) {
    console.error('Failed to load claims:', error);
    setError('Failed to load claims. Please try again.');
  } finally {
    setIsLoading(false);
  }
};

useEffect(() => {
  loadClaims();
}, []);

const handleCreateClaim = async (formData: ClaimCreate) => {
  try {
    const newClaim = await createClaim(formData);
    setClaims(prev => [newClaim, ...prev]);
    setShowCreateModal(false);
    showToast('Claim created successfully', 'success');
  } catch (error) {
    showToast('Failed to create claim', 'error');
  }
};
```

---

## Styling System

### Tailwind CSS Configuration

```javascript
// tailwind.config.js (implied)
module.exports = {
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        primary: {
          50: '#EEF2FF',
          600: '#4F46E5',
          700: '#4338CA'
        }
      },
      backdropBlur: {
        '2xl': '40px'
      }
    }
  }
}
```

### Design Tokens

```tsx
// constants.ts
export const COLORS = {
  primary: '#4F46E5',      // Indigo-600
  success: '#10B981',      // Green-500
  warning: '#F59E0B',      // Amber-500
  danger: '#EF4444',       // Red-500
  gray: {
    50: '#F9FAFB',
    900: '#111827'
  }
};

export const RISK_COLORS = {
  low: '#10B981',          // Green
  medium: '#F59E0B',       // Yellow
  high: '#EF4444',         // Red
  critical: '#DC2626'      // Dark Red
};
```

### Utility Class Patterns

```tsx
// Glassmorphism effect
className="bg-white/80 dark:bg-[#1C1C1E]/80 backdrop-blur-2xl"

// Gradient backgrounds
className="bg-gradient-to-br from-indigo-500 to-purple-600"

// Smooth transitions
className="transition-all duration-300 ease-in-out"

// Dark mode support
className="text-gray-900 dark:text-white"
```

---

## Key Features

### 1. Dark Mode Toggle

```tsx
const [isDarkMode, setIsDarkMode] = useState(true);

useEffect(() => {
  if (isDarkMode) {
    document.documentElement.classList.add('dark');
  } else {
    document.documentElement.classList.remove('dark');
  }
}, [isDarkMode]);

// Toggle button
<button onClick={() => setIsDarkMode(!isDarkMode)}>
  {isDarkMode ? <Sun /> : <Moon />}
</button>
```

### 2. Notification System

```tsx
// Notification dropdown
<div className="relative">
  <button onClick={() => setShowNotifications(!showNotifications)}>
    <Bell className="w-5 h-5" />
    {unreadCount > 0 && (
      <span className="absolute -top-1 -right-1 bg-red-500 text-white text-xs rounded-full w-4 h-4">
        {unreadCount}
      </span>
    )}
  </button>
  
  {showNotifications && (
    <div className="absolute right-0 mt-2 w-80 bg-white dark:bg-gray-800 rounded-lg shadow-xl">
      {notifications.map(notif => (
        <NotificationItem key={notif.id} notification={notif} />
      ))}
    </div>
  )}
</div>
```

### 3. Toast Notifications

```tsx
export const Toast: React.FC<ToastProps> = ({ message, type, onClose }) => {
  useEffect(() => {
    const timer = setTimeout(onClose, 3000);
    return () => clearTimeout(timer);
  }, [onClose]);
  
  const colors = {
    success: 'bg-green-500',
    error: 'bg-red-500',
    info: 'bg-blue-500'
  };
  
  return (
    <motion.div
      initial={{ opacity: 0, y: -20 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -20 }}
      className={cn('fixed top-4 right-4 px-6 py-3 rounded-lg text-white shadow-lg', colors[type])}
    >
      {message}
    </motion.div>
  );
};
```

### 4. Data Visualization (Recharts)

```tsx
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';

<ResponsiveContainer width="100%" height={280}>
  <LineChart data={fraudTrends}>
    <XAxis 
      dataKey="month" 
      stroke="#9CA3AF"
    />
    <YAxis stroke="#9CA3AF" />
    <Tooltip 
      contentStyle={{
        backgroundColor: '#1F2937',
        border: 'none',
        borderRadius: '8px'
      }}
    />
    <Line 
      type="monotone" 
      dataKey="detected" 
      stroke="#EF4444" 
      strokeWidth={2}
    />
    <Line 
      type="monotone" 
      dataKey="prevented" 
      stroke="#10B981" 
      strokeWidth={2}
    />
  </LineChart>
</ResponsiveContainer>
```

### 5. Responsive Design

```tsx
// Mobile-first responsive classes
<div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
  {/* Cards */}
</div>

// Sidebar responsive
<aside className={cn(
  "fixed left-0 top-0 h-screen bg-white dark:bg-[#1C1C1E]",
  "transition-all duration-300",
  sidebarExpanded ? "w-64" : "w-20",
  "md:block hidden"  // Hide on mobile
)}>
```

---

## Performance Optimizations

### 1. Code Splitting (Vite)
```tsx
// Lazy loading
const Dashboard = lazy(() => import('./views/Dashboard'));
const Claims = lazy(() => import('./views/Claims'));

<Suspense fallback={<LoadingSpinner />}>
  {activeView === 'dashboard' && <Dashboard />}
</Suspense>
```

### 2. Memoization
```tsx
const expensiveClaims = useMemo(() => {
  return claims.filter(c => c.amount > 100000);
}, [claims]);

const ClaimRow = React.memo(({ claim }) => (
  <tr>{/* ... */}</tr>
));
```

### 3. Debouncing Search
```tsx
const [searchQuery, setSearchQuery] = useState('');
const debouncedSearch = useMemo(
  () => debounce((value: string) => {
    performSearch(value);
  }, 300),
  []
);

<Input 
  onChange={(e) => {
    setSearchQuery(e.target.value);
    debouncedSearch(e.target.value);
  }}
/>
```

---

**Frontend Version**: 1.0.0  
**Last Updated**: February 16, 2026  
**Build Tool**: Vite 6.2.0  
**Framework**: React 19.2.4  
