import { useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Switch } from '@/components/ui/switch';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { useToast } from '@/hooks/use-toast';
import { Copy, RefreshCw } from 'lucide-react';

export default function SettingsPage() {
  const [profile, setProfile] = useState({ fullName: 'Alex Chen', email: 'analyst@malvion.com', timezone: 'America/New_York' });
  const [notifications, setNotifications] = useState({ emailOnComplete: true, emailOnMalicious: true, weeklyDigest: false });
  const [apiKey] = useState('mlv_prod_xxxxxxxxxxxxxxxxxxxx');
  const { toast } = useToast();

  return (
    <div className="p-8 max-w-3xl mx-auto">
      <div className="mb-8"><h1 className="text-3xl font-bold mb-2">Settings</h1><p className="text-muted-foreground">Manage your account and preferences</p></div>

      <Tabs defaultValue="profile">
        <TabsList className="mb-6"><TabsTrigger value="profile">Profile</TabsTrigger><TabsTrigger value="notifications">Notifications</TabsTrigger><TabsTrigger value="api">API Access</TabsTrigger></TabsList>

        <TabsContent value="profile">
          <Card><CardHeader><CardTitle>Profile Settings</CardTitle></CardHeader><CardContent className="space-y-4">
            <div className="space-y-2"><Label>Full Name</Label><Input value={profile.fullName} onChange={(e) => setProfile({ ...profile, fullName: e.target.value })} /></div>
            <div className="space-y-2"><Label>Email</Label><Input value={profile.email} disabled /></div>
            <Button onClick={() => toast({ title: 'Profile Updated' })}>Save Changes</Button>
          </CardContent></Card>
        </TabsContent>

        <TabsContent value="notifications">
          <Card><CardHeader><CardTitle>Notification Preferences</CardTitle></CardHeader><CardContent className="space-y-6">
            <div className="flex items-center justify-between"><div><p className="font-medium">Analysis Complete</p><p className="text-sm text-muted-foreground">Get notified when analyses finish</p></div><Switch checked={notifications.emailOnComplete} onCheckedChange={(c) => setNotifications({ ...notifications, emailOnComplete: c })} /></div>
            <div className="flex items-center justify-between"><div><p className="font-medium">Malicious Detection</p><p className="text-sm text-muted-foreground">Immediate alerts for malicious files</p></div><Switch checked={notifications.emailOnMalicious} onCheckedChange={(c) => setNotifications({ ...notifications, emailOnMalicious: c })} /></div>
            <div className="flex items-center justify-between"><div><p className="font-medium">Weekly Digest</p><p className="text-sm text-muted-foreground">Summary of weekly activity</p></div><Switch checked={notifications.weeklyDigest} onCheckedChange={(c) => setNotifications({ ...notifications, weeklyDigest: c })} /></div>
            <Button onClick={() => toast({ title: 'Preferences Saved' })}>Save Preferences</Button>
          </CardContent></Card>
        </TabsContent>

        <TabsContent value="api">
          <Card><CardHeader><CardTitle>API Access</CardTitle></CardHeader><CardContent className="space-y-4">
            <div className="space-y-2"><Label>API Key</Label><div className="flex gap-2"><Input value={apiKey} readOnly className="font-mono" /><Button variant="outline" size="icon" onClick={() => { navigator.clipboard.writeText(apiKey); toast({ title: 'Copied!' }); }}><Copy className="w-4 h-4" /></Button></div></div>
            <Button variant="outline"><RefreshCw className="w-4 h-4 mr-2" />Regenerate Key</Button>
          </CardContent></Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
