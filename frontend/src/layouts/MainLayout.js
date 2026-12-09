/**
 * GOD'S ASSYLUM — Main Layout (Sidebar + Content)
 */
import React from 'react';
import { Outlet } from 'react-router-dom';
import Sidebar from './Sidebar';
import { NotificationProvider } from '../context/NotificationContext';
import '../styles/layout.css';

export default function MainLayout() {
  return (
    <NotificationProvider>
      <div className="layout">
        <div className="animated-bg" />
        <Sidebar />
        <main className="layout-content">
          <Outlet />
        </main>
      </div>
    </NotificationProvider>
  );
}
