'use client';

import { ToastProvider } from '@/components/Toast';
import { CommandPalette } from '@/components/CommandPalette';
import { SocketProvider } from '@/components/providers/SocketProvider';
import NotificationFeed from '@/components/NotificationFeed';

export function Providers({ children }: { children: React.ReactNode }) {
    return (
        <SocketProvider>
            <ToastProvider>
                {children}
                <CommandPalette />
                <NotificationFeed />
            </ToastProvider>
        </SocketProvider>
    );
}
