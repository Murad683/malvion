import { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { useToast } from '@/hooks/use-toast';
import { adminService } from '@/services/adminService';
import { User } from '@/services/authService';

export default function AdminUsersPage() {
  const [users, setUsers] = useState<User[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const { toast } = useToast();

  useEffect(() => { adminService.getUsers().then(setUsers).finally(() => setIsLoading(false)); }, []);

  const handleRoleChange = async (userId: string, role: User['role']) => {
    try {
      const updated = await adminService.updateUserRole(userId, role);
      setUsers(users.map(u => u.id === userId ? updated : u));
      toast({ title: 'Role Updated' });
    } catch { toast({ title: 'Error', variant: 'destructive' }); }
  };

  const handleToggleStatus = async (userId: string) => {
    try {
      const updated = await adminService.toggleUserStatus(userId);
      setUsers(users.map(u => u.id === userId ? updated : u));
      toast({ title: 'Status Updated' });
    } catch { toast({ title: 'Error', variant: 'destructive' }); }
  };

  if (isLoading) return <div className="p-8 flex justify-center"><div className="w-8 h-8 border-4 border-primary border-t-transparent rounded-full animate-spin" /></div>;

  return (
    <div className="p-8">
      <div className="mb-8"><h1 className="text-3xl font-bold mb-2">User Management</h1><p className="text-muted-foreground">Manage user accounts and permissions</p></div>
      <Card><CardContent className="p-0">
        <table className="w-full">
          <thead><tr className="border-b border-border"><th className="text-left p-4 text-sm font-medium text-muted-foreground">User</th><th className="text-left p-4 text-sm font-medium text-muted-foreground">Role</th><th className="text-left p-4 text-sm font-medium text-muted-foreground">Status</th><th className="text-left p-4 text-sm font-medium text-muted-foreground">Joined</th><th className="p-4"></th></tr></thead>
          <tbody>
            {users.map(u => (
              <tr key={u.id} className="border-b border-border">
                <td className="p-4"><p className="font-medium">{u.fullName}</p><p className="text-sm text-muted-foreground">{u.email}</p></td>
                <td className="p-4"><Select value={u.role} onValueChange={(v) => handleRoleChange(u.id, v as User['role'])}><SelectTrigger className="w-32"><SelectValue /></SelectTrigger><SelectContent><SelectItem value="ANALYST">Analyst</SelectItem><SelectItem value="ADMIN">Admin</SelectItem><SelectItem value="MANAGER">Manager</SelectItem></SelectContent></Select></td>
                <td className="p-4"><Badge variant={u.status === 'active' ? 'success' : 'secondary'}>{u.status}</Badge></td>
                <td className="p-4 text-sm text-muted-foreground">{new Date(u.createdAt).toLocaleDateString()}</td>
                <td className="p-4"><Button variant="outline" size="sm" onClick={() => handleToggleStatus(u.id)}>{u.status === 'active' ? 'Disable' : 'Enable'}</Button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </CardContent></Card>
    </div>
  );
}
