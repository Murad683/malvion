import { Link, useLocation } from 'react-router-dom';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/button';
import {
  LayoutDashboard,
  FileSearch,
  Upload,
  Settings,
  Users,
  LogOut,
  ChevronLeft,
  ChevronRight,
  X,
} from 'lucide-react';
import { useState } from 'react';
import { cn } from '@/lib/utils';

const navItems = [
  { name: 'Dashboard', href: '/app/dashboard', icon: LayoutDashboard },
  { name: 'Analyses', href: '/app/analyses', icon: FileSearch },
  { name: 'Upload Sample', href: '/app/upload', icon: Upload },
  { name: 'Settings', href: '/app/settings', icon: Settings },
];

const adminItems = [
  { name: 'Users', href: '/app/admin/users', icon: Users },
];

const ICON_LOGO = '/favicon.ico';

type AppSidebarProps = {
  mobileOpen: boolean;
  onMobileClose: () => void;
};

export function AppSidebar({ mobileOpen, onMobileClose }: AppSidebarProps) {
  const [collapsed, setCollapsed] = useState(false);
  const location = useLocation();
  const { user, logout } = useAuth();

  const isActive = (href: string) => location.pathname === href || location.pathname.startsWith(href + '/');
  const isAdmin = user?.role === 'ADMIN';

  return (
    <aside
      className={cn(
        'fixed md:relative inset-y-0 left-0 z-40 bg-sidebar border-r border-sidebar-border flex flex-col transition-all duration-300',
        collapsed ? 'md:w-16' : 'md:w-64',
        mobileOpen ? 'translate-x-0 w-64 shadow-xl' : '-translate-x-full md:translate-x-0'
      )}
      aria-label="Sidebar"
    >
      {/* Header */}
      <div className={cn('p-4 border-b border-sidebar-border flex items-center justify-between', collapsed && 'px-3')}>
        <Link to="/app/dashboard" className="flex items-center gap-2" onClick={onMobileClose}>
          <img src={ICON_LOGO} alt="Malvion" className="w-9 h-9 rounded-md shadow-sm" />
        </Link>
        <button
          className="md:hidden p-2 rounded-lg hover:bg-sidebar-accent text-sidebar-foreground/70"
          onClick={onMobileClose}
          aria-label="Close menu"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      {/* Navigation */}
      <nav className="flex-1 p-3 space-y-1 overflow-y-auto">
        {navItems.map((item) => (
          <Link
            key={item.href}
            to={item.href}
            onClick={onMobileClose}
            className={cn(
              'flex items-center gap-3 px-3 py-2.5 rounded-lg transition-colors',
              isActive(item.href)
                ? 'bg-sidebar-accent text-sidebar-primary'
                : 'text-sidebar-foreground/70 hover:bg-sidebar-accent hover:text-sidebar-foreground'
            )}
          >
            <item.icon className="w-5 h-5 flex-shrink-0" />
            {!collapsed && <span className="text-sm font-medium">{item.name}</span>}
          </Link>
        ))}

        {isAdmin && (
          <>
            <div className={cn('pt-4 pb-2', !collapsed && 'px-3')}>
              {!collapsed && <p className="text-xs font-medium text-sidebar-foreground/50 uppercase">Admin</p>}
            </div>
            {adminItems.map((item) => (
              <Link
                key={item.href}
                to={item.href}
                onClick={onMobileClose}
                className={cn(
                  'flex items-center gap-3 px-3 py-2.5 rounded-lg transition-colors',
                  isActive(item.href)
                    ? 'bg-sidebar-accent text-sidebar-primary'
                    : 'text-sidebar-foreground/70 hover:bg-sidebar-accent hover:text-sidebar-foreground'
                )}
              >
                <item.icon className="w-5 h-5 flex-shrink-0" />
                {!collapsed && <span className="text-sm font-medium">{item.name}</span>}
              </Link>
            ))}
          </>
        )}
      </nav>

      {/* User section */}
      <div className="p-3 border-t border-sidebar-border">
        {!collapsed && user && (
          <div className="px-3 py-2 mb-2">
            <p className="text-sm font-medium text-sidebar-foreground truncate">{user.fullName}</p>
            <p className="text-xs text-sidebar-foreground/50 truncate">{user.role}</p>
          </div>
        )}
        <Button
          variant="ghost"
          onClick={logout}
          className={cn(
            'w-full justify-start text-sidebar-foreground/70 hover:text-destructive hover:bg-destructive/10',
            collapsed && 'justify-center px-0'
          )}
        >
          <LogOut className="w-5 h-5" />
          {!collapsed && <span className="ml-3">Logout</span>}
        </Button>
      </div>

      {/* Collapse toggle */}
      <button
        onClick={() => setCollapsed(!collapsed)}
        className="hidden md:flex absolute -right-3 top-20 w-6 h-6 rounded-full bg-card border border-border items-center justify-center text-muted-foreground hover:text-foreground transition-colors"
        aria-label="Toggle collapse"
      >
        {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
      </button>
    </aside>
  );
}
