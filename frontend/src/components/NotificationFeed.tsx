"use client";

import React, { useEffect, useState } from 'react';
import { useSocket } from './providers/SocketProvider';
import { X, Bell, Info, AlertTriangle, CheckCircle } from 'lucide-react';

interface Notification {
    id: string;
    title: string;
    message: string;
    type: 'info' | 'success' | 'warning' | 'error';
    timestamp: string;
}

export default function NotificationFeed() {
    const { lastMessage } = useSocket();
    const [notifications, setNotifications] = useState<Notification[]>([]);
    const [showFeed, setShowFeed] = useState(false);

    useEffect(() => {
        if (lastMessage) {
            const newNotification: Notification = {
                id: Date.now().toString(),
                title: lastMessage.title || 'Notification',
                message: lastMessage.message || '',
                type: lastMessage.type || 'info',
                timestamp: new Date().toLocaleTimeString()
            };

            setNotifications(prev => [newNotification, ...prev].slice(0, 10)); // Keep last 10

            // Auto-show feed on new message
            setShowFeed(true);

            // Auto-hide after 5 seconds
            const timer = setTimeout(() => setShowFeed(false), 5000);
            return () => clearTimeout(timer);
        }
    }, [lastMessage]);

    const getIcon = (type: string) => {
        switch (type) {
            case 'success': return <CheckCircle className="w-4 h-4 text-green-400" />;
            case 'warning': return <AlertTriangle className="w-4 h-4 text-yellow-400" />;
            case 'error': return <AlertTriangle className="w-4 h-4 text-red-400" />;
            default: return <Info className="w-4 h-4 text-blue-400" />;
        }
    };

    return (
        <div className="fixed top-20 right-4 z-50 w-80 space-y-2 pointer-events-none">
            {/* Live Toast (Last Notification) */}
            {showFeed && notifications.length > 0 && (
                <div className="bg-gray-900 border border-gray-700 rounded-lg shadow-lg p-4 pointer-events-auto transform transition-all duration-300 animate-slide-in-right">
                    <div className="flex items-start justify-between">
                        <div className="flex items-center gap-2">
                            {getIcon(notifications[0].type)}
                            <h4 className="font-medium text-white text-sm">{notifications[0].title}</h4>
                        </div>
                        <button onClick={() => setShowFeed(false)} className="text-gray-500 hover:text-white">
                            <X className="w-4 h-4" />
                        </button>
                    </div>
                    <p className="text-gray-400 text-xs mt-1 ml-6">{notifications[0].message}</p>
                    <p className="text-gray-600 text-[10px] mt-2 ml-6">{notifications[0].timestamp}</p>
                </div>
            )}

            {/* Toggle History Button (Always Visible if items exist) */}
            {notifications.length > 0 && !showFeed && (
                <button
                    onClick={() => setShowFeed(true)}
                    className="pointer-events-auto bg-gray-800 border border-gray-700 rounded-full p-2 hover:bg-gray-700 transition-colors shadow-lg float-right"
                >
                    <Bell className="w-5 h-5 text-gray-400" />
                    <span className="absolute top-0 right-0 w-3 h-3 bg-red-500 rounded-full border-2 border-gray-900"></span>
                </button>
            )}
        </div>
    );
}
