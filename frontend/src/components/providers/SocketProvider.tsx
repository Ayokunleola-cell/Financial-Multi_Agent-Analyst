"use client";

import React, { createContext, useContext, useEffect, useState } from 'react';
import { io, Socket } from 'socket.io-client';

interface SocketContextType {
    socket: Socket | null;
    isConnected: boolean;
    lastMessage: any;
}

const SocketContext = createContext<SocketContextType>({
    socket: null,
    isConnected: false,
    lastMessage: null,
});

export const useSocket = () => useContext(SocketContext);

export const SocketProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
    const [socket, setSocket] = useState<Socket | null>(null);
    const [isConnected, setIsConnected] = useState(false);
    const [lastMessage, setLastMessage] = useState<any>(null);

    useEffect(() => {
        // In development, Next.js proxy forwards /socket.io to backend
        const socketInstance = io({
            path: '/socket.io',
            transports: ['websocket'],
            autoConnect: true,
        });

        socketInstance.on('connect', () => {
            console.log('Socket connected:', socketInstance.id);
            setIsConnected(true);
            socketInstance.emit('authenticate', { user_id: 'user_1', token: 'mock-token' });
        });

        socketInstance.on('disconnect', () => {
            console.log('Socket disconnected');
            setIsConnected(false);
        });

        // Listen for generic notifications
        socketInstance.on('notification', (data) => {
            console.log('Notification received:', data);
            setLastMessage(data);
        });

        setSocket(socketInstance);

        return () => {
            socketInstance.disconnect();
        };
    }, []);

    return (
        <SocketContext.Provider value={{ socket, isConnected, lastMessage }}>
            {children}
        </SocketContext.Provider>
    );
};
