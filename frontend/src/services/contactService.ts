const delay = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));

export interface ContactRequest {
  name: string;
  company: string;
  email: string;
  role: string;
  message: string;
}

export const contactService = {
  async submitContactRequest(data: ContactRequest): Promise<{ message: string }> {
    await delay(1000);
    return { message: 'Thank you for your interest! Our team will reach out within 24 hours.' };
  },
};

export default contactService;
