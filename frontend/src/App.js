/**
 * GOD'S ASSYLUM — Main Application & Route Definition
 */
import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';

import { AuthProvider } from './context/AuthContext';
import { ToastProvider } from './context/ToastContext';

import ProtectedRoute from './components/ProtectedRoute';
import PublicRoute from './components/PublicRoute';
import MainLayout from './layouts/MainLayout';

// Active Phase Pages
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import SetupPage from './pages/SetupPage';
import HomePage from './pages/HomePage';
import ProfilePage from './pages/ProfilePage';
import SettingsPage from './pages/SettingsPage';
import AdminPage from './pages/AdminPage';
import GroupChatPage from './pages/GroupChatPage';
import PrivateChatPage from './pages/PrivateChatPage';
import ArenaPage from './pages/ArenaPage';
import MultiplayerZonePage from './pages/MultiplayerZonePage';
import LeaderboardPage from './pages/LeaderboardPage';
import GameHistoryPage from './pages/GameHistoryPage';
import QuestionBankPage from './pages/QuestionBankPage';
import GalleryPage from './pages/GalleryPage';

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <ToastProvider>
          <Routes>
            {/* Public authentication routes */}
            <Route
              path="/login"
              element={
                <PublicRoute>
                  <LoginPage />
                </PublicRoute>
              }
            />
            <Route
              path="/register"
              element={
                <PublicRoute>
                  <RegisterPage />
                </PublicRoute>
              }
            />
            <Route
              path="/setup"
              element={
                <PublicRoute>
                  <SetupPage />
                </PublicRoute>
              }
            />

            {/* Protected application routes within MainLayout */}
            <Route
              element={
                <ProtectedRoute>
                  <MainLayout />
                </ProtectedRoute>
              }
            >
              <Route path="/" element={<HomePage />} />
              <Route path="/profile" element={<ProfilePage />} />
              <Route path="/profile/:username" element={<ProfilePage />} />
              <Route path="/settings" element={<SettingsPage />} />

              {/* Admin Dashboard */}
              <Route
                path="/admin"
                element={
                  <ProtectedRoute requireAdmin={true}>
                    <AdminPage />
                  </ProtectedRoute>
                }
              />

              {/* Phase 4: Group & Private Messaging */}
              <Route path="/chat" element={<GroupChatPage />} />
              <Route path="/private-chat" element={<PrivateChatPage />} />
              <Route path="/private-chat/:conversationId" element={<PrivateChatPage />} />

              {/* Phase 5, 6 & 7: Gaming Arena, Multiplayer, Leaderboards & History */}
              <Route path="/arena" element={<ArenaPage />} />
              <Route path="/multiplayer" element={<MultiplayerZonePage />} />
              <Route path="/leaderboard" element={<LeaderboardPage />} />
              <Route path="/history" element={<GameHistoryPage />} />
              <Route path="/questions" element={<QuestionBankPage />} />

              {/* Phase 8: Private Photo Gallery */}
              <Route path="/gallery" element={<GalleryPage />} />
            </Route>

            {/* Fallback */}
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </ToastProvider>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
