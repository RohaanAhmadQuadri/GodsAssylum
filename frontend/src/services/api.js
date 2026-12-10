/**
 * GOD'S ASSYLUM — API Service Layer
 * Centralized HTTP client for all backend communication.
 */

const API_BASE = process.env.REACT_APP_API_URL || '';

/**
 * Get the CSRF token from cookies.
 */
function getCsrfToken() {
  const match = document.cookie.match(/(?:^|;\s*)ga_csrf=([^;]*)/);
  return match ? decodeURIComponent(match[1]) : null;
}

/**
 * Core fetch wrapper with CSRF, credentials, and error handling.
 */
async function request(endpoint, options = {}) {
  const url = `${API_BASE}${endpoint}`;
  const headers = {
    ...(options.headers || {}),
  };

  // Add JSON content type unless it's FormData
  if (!(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
  }

  // Add CSRF token for state-changing methods
  const method = (options.method || 'GET').toUpperCase();
  if (['POST', 'PUT', 'DELETE', 'PATCH'].includes(method)) {
    const csrf = getCsrfToken();
    if (csrf) {
      headers['X-CSRF-Token'] = csrf;
    }
  }

  const response = await fetch(url, {
    ...options,
    headers,
    credentials: 'include', // Always send cookies
  });

  // Handle non-JSON responses
  const contentType = response.headers.get('content-type');
  if (!contentType || !contentType.includes('application/json')) {
    if (!response.ok) {
      throw new ApiError('Request failed', response.status);
    }
    return response;
  }

  const data = await response.json();

  if (!response.ok) {
    throw new ApiError(
      data.detail || data.message || 'Request failed',
      response.status,
      data
    );
  }

  return data;
}

class ApiError extends Error {
  constructor(message, status, data = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.data = data;
  }
}

// ── Auth ──
export const authAPI = {
  getCSRFToken: () => request('/api/auth/csrf-token'),

  login: (username, password, totpCode = null) =>
    request('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password, totp_code: totpCode }),
    }),

  register: (data) =>
    request('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  logout: () =>
    request('/api/auth/logout', {
      method: 'POST',
    }),

  getMe: () => request('/api/auth/me'),

  setupMFA: () =>
    request('/api/auth/mfa/setup', {
      method: 'POST',
    }),

  verifyMFA: (code) =>
    request('/api/auth/mfa/verify', {
      method: 'POST',
      body: JSON.stringify({ code }),
    }),

  disableMFA: (password, code) =>
    request('/api/auth/mfa/disable', {
      method: 'POST',
      body: JSON.stringify({ password, code }),
    }),

  adminRecovery: (username, recoveryCode, newPassword) =>
    request('/api/auth/admin-recovery', {
      method: 'POST',
      body: JSON.stringify({
        username,
        recovery_code: recoveryCode,
        new_password: newPassword,
      }),
    }),

  resetPassword: (token, newPassword) =>
    request('/api/auth/reset-password', {
      method: 'POST',
      body: JSON.stringify({
        token,
        new_password: newPassword,
      }),
    }),
};

// ── Users ──
export const usersAPI = {
  getMyProfile: () => request('/api/users/me'),

  updateMyProfile: (data) =>
    request('/api/users/me', {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  uploadAvatar: (file) => {
    const formData = new FormData();
    formData.append('file', file);
    return request('/api/users/me/avatar', {
      method: 'POST',
      body: formData,
    });
  },

  getUserProfile: (username) => request(`/api/users/${username}`),

  listAllUsers: () => request('/api/users'),
};

// ── Invitations ──
export const invitationsAPI = {
  create: (expiresHours = 72) =>
    request('/api/invitations', {
      method: 'POST',
      body: JSON.stringify({ expires_hours: expiresHours }),
    }),

  listMine: () => request('/api/invitations'),

  validate: (token) => request(`/api/invitations/validate/${token}`),

  revoke: (invitationId) =>
    request(`/api/invitations/${invitationId}`, {
      method: 'DELETE',
    }),
};

// ── Admin ──
export const adminAPI = {
  listUsers: () => request('/api/admin/users'),

  getPendingUsers: () => request('/api/admin/pending-users'),

  approveUser: (userId) =>
    request(`/api/admin/users/${userId}/approve`, {
      method: 'POST',
    }),

  rejectUser: (userId) =>
    request(`/api/admin/users/${userId}/reject`, {
      method: 'POST',
    }),

  suspendUser: (userId) =>
    request(`/api/admin/users/${userId}/suspend`, {
      method: 'POST',
    }),

  unsuspendUser: (userId) =>
    request(`/api/admin/users/${userId}/unsuspend`, {
      method: 'POST',
    }),

  blockUser: (userId) =>
    request(`/api/admin/users/${userId}/block`, {
      method: 'POST',
    }),

  unblockUser: (userId) =>
    request(`/api/admin/users/${userId}/unblock`, {
      method: 'POST',
    }),

  deleteUser: (userId) =>
    request(`/api/admin/users/${userId}`, {
      method: 'DELETE',
    }),

  listInvitations: () => request('/api/admin/invitations'),

  createInvitation: (expiresHours = 72) =>
    request('/api/admin/invitations', {
      method: 'POST',
      body: JSON.stringify({ expires_hours: expiresHours }),
    }),

  revokeInvitation: (invitationId) =>
    request(`/api/admin/invitations/${invitationId}`, {
      method: 'DELETE',
    }),

  getGalleryPhotos: ({ limit = 50, offset = 0, search = '' } = {}) => {
    const query = new URLSearchParams();
    query.set('limit', String(limit));
    query.set('offset', String(offset));
    if (search) query.set('search', search);
    return request(`/api/admin/gallery/photos?${query.toString()}`);
  },

  deleteGalleryPhoto: (photoId) =>
    request(`/api/admin/gallery/photos/${photoId}`, {
      method: 'DELETE',
    }),

  getSecurityLogs: (params = {}) => {
    const query = new URLSearchParams();
    if (params.page) query.set('page', params.page);
    if (params.per_page) query.set('per_page', params.per_page);
    if (params.event_type) query.set('event_type', params.event_type);
    if (params.severity) query.set('severity', params.severity);
    if (params.user_id) query.set('user_id', params.user_id);
    if (params.search) query.set('search', params.search);
    return request(`/api/admin/security-logs?${query.toString()}`);
  },

  getStats: () => request('/api/admin/stats'),

  getRecoveryStatus: () => request('/api/admin/recovery-codes/status'),

  generateRecoveryCodes: (currentPassword) =>
    request('/api/admin/recovery-codes/generate', {
      method: 'POST',
      body: JSON.stringify({ current_password: currentPassword }),
    }),

  issuePasswordResetToken: (userId) =>
    request(`/api/admin/users/${userId}/reset-password-token`, {
      method: 'POST',
    }),

  listSessions: () => request('/api/admin/sessions'),

  revokeSession: (sessionId) =>
    request(`/api/admin/sessions/${sessionId}`, {
      method: 'DELETE',
    }),
};

// ── Setup ──
export const setupAPI = {
  getStatus: () => request('/api/setup/status'),

  createAdmin: (data) =>
    request('/api/setup/admin', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
};

// ── Chat (Group & Private Messaging) ──
export const chatAPI = {
  listMembers: () => request('/api/chat/members'),

  listGames: () => request('/api/chat/games'),

  // Group Chat
  getGroupMessages: (limit = 40, beforeId = null) => {
    const query = new URLSearchParams({ limit: String(limit) });
    if (beforeId) query.set('before_id', beforeId);
    return request(`/api/chat/group/messages?${query.toString()}`);
  },

  sendGroupMessage: (content, replyToId = null) =>
    request('/api/chat/group/messages', {
      method: 'POST',
      body: JSON.stringify({ content, reply_to_id: replyToId }),
    }),

  uploadGroupImage: (file, content = '', replyToId = null) => {
    const formData = new FormData();
    formData.append('file', file);
    if (content) formData.append('content', content);
    if (replyToId) formData.append('reply_to_id', replyToId);
    return request('/api/chat/group/messages/upload', {
      method: 'POST',
      body: formData,
    });
  },

  deleteGroupMessage: (messageId) =>
    request(`/api/chat/group/messages/${messageId}`, {
      method: 'DELETE',
    }),

  // Private Chat
  listConversations: () => request('/api/chat/dm/conversations'),

  startConversation: (targetUserId) =>
    request('/api/chat/dm/conversations', {
      method: 'POST',
      body: JSON.stringify({ target_user_id: targetUserId }),
    }),

  getPrivateMessages: (conversationId, limit = 40, beforeId = null) => {
    const query = new URLSearchParams({ limit: String(limit) });
    if (beforeId) query.set('before_id', beforeId);
    return request(`/api/chat/dm/conversations/${conversationId}/messages?${query.toString()}`);
  },

  sendPrivateMessage: (conversationId, payload) =>
    request(`/api/chat/dm/conversations/${conversationId}/messages`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  uploadPrivateImage: (conversationId, file, content = '', replyToId = null) => {
    const formData = new FormData();
    formData.append('file', file);
    if (content) formData.append('content', content);
    if (replyToId) formData.append('reply_to_id', replyToId);
    return request(`/api/chat/dm/conversations/${conversationId}/messages/upload`, {
      method: 'POST',
      body: formData,
    });
  },

  respondToChallenge: (conversationId, messageId, action) =>
    request(`/api/chat/dm/conversations/${conversationId}/messages/${messageId}/challenge`, {
      method: 'POST',
      body: JSON.stringify({ action }),
    }),

  deletePrivateMessage: (conversationId, messageId) =>
    request(`/api/chat/dm/conversations/${conversationId}/messages/${messageId}`, {
      method: 'DELETE',
    }),
};

// ── Arena (1v1 Games) ──
export const arenaAPI = {
  listMatches: () => request('/api/arena/matches'),

  getQuestionBank: () => request('/api/arena/question-bank'),

  getUserHistory: (username) => request(`/api/arena/history/${username}`),

  createChallenge: (opponentId, gameType = 'tic_tac_toe') =>
    request('/api/arena/challenges', {
      method: 'POST',
      body: JSON.stringify({ opponent_id: opponentId, game_type: gameType }),
    }),

  acceptMatch: (matchId) =>
    request(`/api/arena/matches/${matchId}/accept`, {
      method: 'POST',
    }),

  declineMatch: (matchId) =>
    request(`/api/arena/matches/${matchId}/decline`, {
      method: 'POST',
    }),

  cancelMatch: (matchId) =>
    request(`/api/arena/matches/${matchId}/cancel`, {
      method: 'POST',
    }),

  makeMove: (matchId, payload) =>
    request(`/api/arena/matches/${matchId}/move`, {
      method: 'POST',
      body: JSON.stringify(
        typeof payload === 'number' ? { position: payload } : { move: payload }
      ),
    }),

  forfeitMatch: (matchId) =>
    request(`/api/arena/matches/${matchId}/forfeit`, {
      method: 'POST',
    }),

  rematch: (matchId) =>
    request(`/api/arena/matches/${matchId}/rematch`, {
      method: 'POST',
    }),
};

// ── Multiplayer Game Zone ──
export const multiplayerAPI = {
  listRooms: () => request('/api/multiplayer/rooms'),

  listHistory: () => request('/api/multiplayer/history'),

  getRoom: (roomId) => request(`/api/multiplayer/rooms/${roomId}`),

  createRoom: (payload) =>
    request('/api/multiplayer/rooms', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  joinByCode: (roomCode) =>
    request('/api/multiplayer/rooms/join', {
      method: 'POST',
      body: JSON.stringify({ room_code: roomCode }),
    }),

  leaveRoom: (roomId) =>
    request(`/api/multiplayer/rooms/${roomId}/leave`, {
      method: 'POST',
    }),

  startRoom: (roomId) =>
    request(`/api/multiplayer/rooms/${roomId}/start`, {
      method: 'POST',
    }),

  submitAction: (roomId, payload) =>
    request(`/api/multiplayer/rooms/${roomId}/submit`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  nextRound: (roomId) =>
    request(`/api/multiplayer/rooms/${roomId}/next-round`, {
      method: 'POST',
    }),

  rematch: (roomId) =>
    request(`/api/multiplayer/rooms/${roomId}/rematch`, {
      method: 'POST',
    }),
};

// ── Leaderboard & History ──
export const leaderboardAPI = {
  getGaming: (period = 'all', gameType = 'all') =>
    request(
      `/api/leaderboard/gaming?period=${encodeURIComponent(period)}&game_type=${encodeURIComponent(gameType)}`
    ),

  getActivity: () => request('/api/leaderboard/activity'),
};

export const historyAPI = {
  getMyHistory: (gameType = 'all', limit = 50) =>
    request(
      `/api/history/me?game_type=${encodeURIComponent(gameType)}&limit=${limit}`
    ),
};

// ── Private Photo Gallery ──
export const galleryAPI = {
  listPhotos: ({ limit = 24, offset = 0, username = '', search = '' } = {}) => {
    const query = new URLSearchParams();
    query.set('limit', String(limit));
    query.set('offset', String(offset));
    if (username) query.set('username', username);
    if (search) query.set('search', search);
    return request(`/api/gallery/photos?${query.toString()}`);
  },

  uploadPhoto: (file, caption = '') => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('caption', caption);
    return request('/api/gallery/photos', {
      method: 'POST',
      body: formData,
    });
  },

  updateCaption: (photoId, caption) =>
    request(`/api/gallery/photos/${photoId}`, {
      method: 'PATCH',
      body: JSON.stringify({ caption }),
    }),

  deletePhoto: (photoId) =>
    request(`/api/gallery/photos/${photoId}`, {
      method: 'DELETE',
    }),
};

// ── Code Battle ──
export const codeBattleAPI = {
  getMeta: () => request('/api/code-battle/meta'),

  listMatches: () => request('/api/code-battle/matches'),

  getMatch: (matchId) => request(`/api/code-battle/matches/${matchId}`),

  startSolo: ({ difficulty = 'Any', topic = 'Any', problemId = null } = {}) =>
    request('/api/code-battle/solo', {
      method: 'POST',
      body: JSON.stringify({ difficulty, topic, problem_id: problemId }),
    }),

  joinQueue: ({ difficulty = 'Any', topic = 'Any', language = 'python' } = {}) =>
    request('/api/code-battle/queue', {
      method: 'POST',
      body: JSON.stringify({ difficulty, topic, language }),
    }),

  leaveQueue: () =>
    request('/api/code-battle/queue', {
      method: 'DELETE',
    }),

  challengeFriend: ({ opponentId, difficulty = 'Easy', topic = 'Any', durationSeconds = 900 }) =>
    request('/api/code-battle/challenge', {
      method: 'POST',
      body: JSON.stringify({
        opponent_id: opponentId,
        difficulty,
        topic,
        duration_seconds: durationSeconds,
      }),
    }),

  acceptMatch: (matchId) =>
    request(`/api/code-battle/matches/${matchId}/accept`, {
      method: 'POST',
    }),

  declineOrForfeit: (matchId) =>
    request(`/api/code-battle/matches/${matchId}/decline`, {
      method: 'POST',
    }),

  runCode: (matchId, { language, code, customInput = null }) =>
    request(`/api/code-battle/matches/${matchId}/run`, {
      method: 'POST',
      body: JSON.stringify({
        language,
        code,
        custom_input: customInput,
      }),
    }),

  submitSolution: (matchId, { language, code }) =>
    request(`/api/code-battle/matches/${matchId}/submit`, {
      method: 'POST',
      body: JSON.stringify({ language, code }),
    }),

  updateLeetCodeProfile: ({ leetcodeUsername, preferredLanguage }) =>
    request('/api/code-battle/profile/leetcode', {
      method: 'PUT',
      body: JSON.stringify({
        leetcode_username: leetcodeUsername,
        preferred_language: preferredLanguage,
      }),
    }),

  getMemberProfile: (username) =>
    request(`/api/code-battle/profile/${encodeURIComponent(username)}`),
};

// ===========================================================================
// Code Golf API
// ===========================================================================
export const codeGolfAPI = {
  getMeta: () => request('/api/code-golf/meta'),

  listProblems: (difficulty = 'Any', topic = 'Any') => {
    const q = new URLSearchParams({ difficulty, topic });
    return request(`/api/code-golf/problems?${q.toString()}`);
  },

  listMatches: () => request('/api/code-golf/matches'),

  getMatch: (matchId) => request(`/api/code-golf/matches/${matchId}`),

  challenge: ({ opponentId, difficulty = 'Easy', topic = 'Any', durationSeconds = 300 }) =>
    request('/api/code-golf/challenge', {
      method: 'POST',
      body: JSON.stringify({
        opponent_id: opponentId,
        difficulty,
        topic,
        duration_seconds: durationSeconds,
      }),
    }),

  accept: (matchId) =>
    request(`/api/code-golf/matches/${matchId}/accept`, {
      method: 'POST',
    }),

  decline: (matchId) =>
    request(`/api/code-golf/matches/${matchId}/decline`, {
      method: 'POST',
    }),

  forfeit: (matchId) =>
    request(`/api/code-golf/matches/${matchId}/forfeit`, {
      method: 'POST',
    }),

  startSolo: ({ difficulty = 'Any', topic = 'Any', problemId = null } = {}) =>
    request('/api/code-golf/solo', {
      method: 'POST',
      body: JSON.stringify({
        difficulty,
        topic,
        problem_id: problemId,
      }),
    }),

  submit: (matchId, { language, code }) =>
    request(`/api/code-golf/matches/${matchId}/submit`, {
      method: 'POST',
      body: JSON.stringify({ language, code }),
    }),

  getMyStats: () => request('/api/code-golf/stats/me'),

  getUserStats: (userId) => request(`/api/code-golf/stats/${userId}`),

  getLeaderboard: () => request('/api/code-golf/leaderboard'),
};

// ===========================================================================
// Bug Hunter API (Phase 1 — Core Engine + Solo Hunt)
// ===========================================================================
export const bugHunterAPI = {
  getMeta: () => request('/api/bug-hunter/meta'),

  startSolo: ({ difficulty = 'Any', category = 'Any', language = 'python', challengeId = null } = {}) =>
    request('/api/bug-hunter/solo', {
      method: 'POST',
      body: JSON.stringify({
        difficulty,
        category,
        language,
        challenge_id: challengeId,
      }),
    }),

  getAttempt: (attemptId) => request(`/api/bug-hunter/attempts/${attemptId}`),

  runSamples: (attemptId, { language, code }) =>
    request(`/api/bug-hunter/attempts/${attemptId}/run`, {
      method: 'POST',
      body: JSON.stringify({ language, code }),
    }),

  requestHint: (attemptId) =>
    request(`/api/bug-hunter/attempts/${attemptId}/hint`, {
      method: 'POST',
    }),

  submitFix: (attemptId, { language, code }) =>
    request(`/api/bug-hunter/attempts/${attemptId}/submit`, {
      method: 'POST',
      body: JSON.stringify({ language, code }),
    }),

  getMyStats: () => request('/api/bug-hunter/stats/me'),

  // Phase 2 — 1v1 Bug Duel
  duelList: () => request('/api/bug-hunter/duel/matches'),
  duelGet: (matchId) => request(`/api/bug-hunter/duel/matches/${matchId}`),
  duelChallenge: ({ opponentId, difficulty = 'Easy', category = 'Any', language = 'python', durationSeconds = 300 }) =>
    request('/api/bug-hunter/duel/challenge', {
      method: 'POST',
      body: JSON.stringify({
        opponent_id: opponentId,
        difficulty,
        category,
        language,
        duration_seconds: durationSeconds,
      }),
    }),
  duelAccept: (matchId) => request(`/api/bug-hunter/duel/matches/${matchId}/accept`, { method: 'POST' }),
  duelDecline: (matchId) => request(`/api/bug-hunter/duel/matches/${matchId}/decline`, { method: 'POST' }),
  duelForfeit: (matchId) => request(`/api/bug-hunter/duel/matches/${matchId}/forfeit`, { method: 'POST' }),
  duelJoinQueue: ({ difficulty = 'Any', category = 'Any', language = 'python' } = {}) =>
    request('/api/bug-hunter/duel/queue', {
      method: 'POST',
      body: JSON.stringify({ difficulty, category, language }),
    }),
  duelLeaveQueue: () => request('/api/bug-hunter/duel/queue', { method: 'DELETE' }),
  duelRunSamples: (matchId, { language, code }) =>
    request(`/api/bug-hunter/duel/matches/${matchId}/run`, {
      method: 'POST',
      body: JSON.stringify({ language, code }),
    }),
  duelRequestHint: (matchId) => request(`/api/bug-hunter/duel/matches/${matchId}/hint`, { method: 'POST' }),
  duelSubmitFix: (matchId, { language, code }) =>
    request(`/api/bug-hunter/duel/matches/${matchId}/submit`, {
      method: 'POST',
      body: JSON.stringify({ language, code }),
    }),

  // Phase 3 — Bug Blitz & Boss Hunt
  blitzList: () => request('/api/bug-hunter/blitz'),
  blitzStart: ({ language = 'python', opponentId = null, durationSeconds = 240 } = {}) =>
    request('/api/bug-hunter/blitz/start', {
      method: 'POST',
      body: JSON.stringify({
        language,
        opponent_id: opponentId,
        duration_seconds: durationSeconds,
      }),
    }),
  blitzGet: (sessionId) => request(`/api/bug-hunter/blitz/${sessionId}`),
  blitzAccept: (sessionId) => request(`/api/bug-hunter/blitz/${sessionId}/accept`, { method: 'POST' }),
  blitzSubmit: (sessionId, { language, code }) =>
    request(`/api/bug-hunter/blitz/${sessionId}/submit`, {
      method: 'POST',
      body: JSON.stringify({ language, code }),
    }),
  blitzFinish: (sessionId) => request(`/api/bug-hunter/blitz/${sessionId}/finish`, { method: 'POST' }),

  bossList: () => request('/api/bug-hunter/boss'),
  bossStart: ({ language = 'python', difficulty = 'Any', opponentId = null, durationSeconds = 600 } = {}) =>
    request('/api/bug-hunter/boss/start', {
      method: 'POST',
      body: JSON.stringify({
        language,
        difficulty,
        opponent_id: opponentId,
        duration_seconds: durationSeconds,
      }),
    }),
  bossGet: (matchId) => request(`/api/bug-hunter/boss/${matchId}`),
  bossAccept: (matchId) => request(`/api/bug-hunter/boss/${matchId}/accept`, { method: 'POST' }),
  bossRun: (matchId, { language, code }) =>
    request(`/api/bug-hunter/boss/${matchId}/run`, {
      method: 'POST',
      body: JSON.stringify({ language, code }),
    }),
  bossHint: (matchId) => request(`/api/bug-hunter/boss/${matchId}/hint`, { method: 'POST' }),
  bossSubmit: (matchId, { language, code }) =>
    request(`/api/bug-hunter/boss/${matchId}/submit`, {
      method: 'POST',
      body: JSON.stringify({ language, code }),
    }),

  // Phase 4 — Leaderboard, Achievements, Profile Stats & Daily Challenge
  getLeaderboard: (period = 'all') =>
    request(`/api/bug-hunter/leaderboard?period=${encodeURIComponent(period)}`),
  getUserStats: (userId) => request(`/api/bug-hunter/stats/${userId}`),
  getAchievements: () => request('/api/bug-hunter/achievements'),
  getDaily: () => request('/api/bug-hunter/daily'),
  submitDaily: ({ language, code, elapsedSeconds = 30 }) =>
    request('/api/bug-hunter/daily/submit', {
      method: 'POST',
      body: JSON.stringify({ language, code, elapsed_seconds: elapsedSeconds }),
    }),
};

export { ApiError };
export default request;
