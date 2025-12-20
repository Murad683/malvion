const delay = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));

export interface ProfileSettings {
  fullName: string;
  email: string;
  timezone: string;
  language: string;
}

export interface NotificationSettings {
  emailOnAnalysisComplete: boolean;
  emailOnMaliciousDetection: boolean;
  emailWeeklyDigest: boolean;
  browserNotifications: boolean;
}

export interface ApiKey {
  id: string;
  name: string;
  key: string;
  createdAt: string;
  lastUsed?: string;
}

export const settingsService = {
  async getProfile(): Promise<ProfileSettings> {
    await delay(300);
    return {
      fullName: 'Alex Chen',
      email: 'analyst@malvion.com',
      timezone: 'America/New_York',
      language: 'en',
    };
  },

  async updateProfile(data: Partial<ProfileSettings>): Promise<ProfileSettings> {
    await delay(500);
    return {
      fullName: data.fullName || 'Alex Chen',
      email: data.email || 'analyst@malvion.com',
      timezone: data.timezone || 'America/New_York',
      language: data.language || 'en',
    };
  },

  async getNotificationSettings(): Promise<NotificationSettings> {
    await delay(300);
    return {
      emailOnAnalysisComplete: true,
      emailOnMaliciousDetection: true,
      emailWeeklyDigest: false,
      browserNotifications: true,
    };
  },

  async updateNotificationSettings(data: Partial<NotificationSettings>): Promise<NotificationSettings> {
    await delay(500);
    return {
      emailOnAnalysisComplete: data.emailOnAnalysisComplete ?? true,
      emailOnMaliciousDetection: data.emailOnMaliciousDetection ?? true,
      emailWeeklyDigest: data.emailWeeklyDigest ?? false,
      browserNotifications: data.browserNotifications ?? true,
    };
  },

  async getApiKeys(): Promise<ApiKey[]> {
    await delay(300);
    return [
      {
        id: '1',
        name: 'Production API Key',
        key: 'mlv_prod_xxxxxxxxxxxxxxxxxxxx',
        createdAt: '2024-11-15T10:00:00Z',
        lastUsed: '2024-12-07T08:30:00Z',
      },
    ];
  },

  async regenerateApiKey(id: string): Promise<ApiKey> {
    await delay(800);
    return {
      id,
      name: 'Production API Key',
      key: `mlv_prod_${crypto.randomUUID().replace(/-/g, '').slice(0, 20)}`,
      createdAt: new Date().toISOString(),
    };
  },
};

export default settingsService;
