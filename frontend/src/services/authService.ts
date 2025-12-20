import { apiClient } from './apiClient';

export interface User {
  id: string;
  email: string;
  fullName: string;
  companyName: string;
  role: 'ANALYST' | 'ADMIN' | 'MANAGER';
  createdAt: string;
  status: 'active' | 'disabled';
}

export interface LoginCredentials {
  email: string;
  password: string;
}

export interface RegisterData {
  fullName: string;
  email: string;
  companyName: string;
  jobRole: string;
  password: string;
}

export interface AuthResponse {
  token: string;
  user: User;
}

// Mock data for development
const mockUsers: User[] = [
  {
    id: '1',
    email: 'analyst@malvion.com',
    fullName: 'Alex Chen',
    companyName: 'Malvion Security',
    role: 'ANALYST',
    createdAt: '2024-01-15T10:00:00Z',
    status: 'active',
  },
  {
    id: '2',
    email: 'admin@malvion.com',
    fullName: 'Sarah Miller',
    companyName: 'Malvion Security',
    role: 'ADMIN',
    createdAt: '2024-01-10T10:00:00Z',
    status: 'active',
  },
];

const delay = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));

export const authService = {
  async login(credentials: LoginCredentials): Promise<AuthResponse> {
    // Simulate API call
    await delay(800);
    
    // For demo, accept any valid email format with password "demo123"
    if (credentials.password === 'demo123' || credentials.password.length >= 6) {
      const mockUser = mockUsers.find(u => u.email === credentials.email) || {
        id: crypto.randomUUID(),
        email: credentials.email,
        fullName: credentials.email.split('@')[0],
        companyName: 'Demo Company',
        role: 'ANALYST' as const,
        createdAt: new Date().toISOString(),
        status: 'active' as const,
      };

      const mockToken = btoa(JSON.stringify({ userId: mockUser.id, exp: Date.now() + 86400000 }));
      
      return {
        token: mockToken,
        user: mockUser,
      };
    }
    
    throw new Error('Invalid email or password');
  },

  async register(data: RegisterData): Promise<{ message: string }> {
    // Simulate API call
    await delay(1000);
    
    // For demo, just simulate success
    return { message: 'Registration successful! Please check your email to verify your account.' };
  },

  async getCurrentUser(): Promise<User> {
    // Simulate API call
    await delay(300);
    
    const token = localStorage.getItem('malvion_token');
    if (!token) {
      throw new Error('Not authenticated');
    }

    // Return mock user
    return mockUsers[0];
  },

  async logout(): Promise<void> {
    localStorage.removeItem('malvion_token');
  },
};

export default authService;
