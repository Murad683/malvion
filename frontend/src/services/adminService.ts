import { User } from './authService';

const delay = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));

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
  {
    id: '3',
    email: 'manager@malvion.com',
    fullName: 'John Smith',
    companyName: 'Malvion Security',
    role: 'MANAGER',
    createdAt: '2024-02-20T10:00:00Z',
    status: 'active',
  },
  {
    id: '4',
    email: 'analyst2@malvion.com',
    fullName: 'Emily Davis',
    companyName: 'Malvion Security',
    role: 'ANALYST',
    createdAt: '2024-03-01T10:00:00Z',
    status: 'disabled',
  },
];

export const adminService = {
  async getUsers(): Promise<User[]> {
    await delay(500);
    return mockUsers;
  },

  async updateUserRole(userId: string, role: User['role']): Promise<User> {
    await delay(500);
    const user = mockUsers.find(u => u.id === userId);
    if (!user) throw new Error('User not found');
    return { ...user, role };
  },

  async toggleUserStatus(userId: string): Promise<User> {
    await delay(500);
    const user = mockUsers.find(u => u.id === userId);
    if (!user) throw new Error('User not found');
    return { ...user, status: user.status === 'active' ? 'disabled' : 'active' };
  },
};

export default adminService;
