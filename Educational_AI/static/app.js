const API_BASE = '/api';

// State
let token = sessionStorage.getItem('token');
let userName = sessionStorage.getItem('userName');
let academicId = sessionStorage.getItem('academicId');
let currentSessionId = null;
let activeTopic = null;
let quizPending = false;
let quizTopic = "";
let lastQuizQuestion = "";
let isReadOnly = false;
let uiLang = localStorage.getItem('uiLang') || 'ar';

// Translations
const translations = {
    ar: {
        appTitle: '<i class="fa-solid fa-graduation-cap"></i> AI Tutor Pro',
        loginTab: 'تسجيل الدخول',
        signupTab: 'حساب جديد',
        loginIdPlaceholder: 'الرقم الأكاديمي (9 أرقام)',
        loginPwdPlaceholder: 'كلمة المرور',
        loginBtn: 'دخول',
        signupNamePlaceholder: 'الاسم الكامل',
        signupIdPlaceholder: 'الرقم الأكاديمي (9 أرقام)',
        signupPwdPlaceholder: 'كلمة المرور',
        signupBtn: 'إنشاء حساب',
        academicIdCaption: 'الرقم الأكاديمي',
        scoreLabel: '🎯 النقاط:',
        streakLabel: '🔥 سلسلة إجابات: ',
        masteredTopicsHeader: '✅ مواضيع متقنة',
        chatHistoryHeader: '📜 سجل المحادثات',
        teachingStyleNormal: 'أسلوب الشرح: عادي',
        teachingStyleSimple: 'أسلوب الشرح: مبسط جداً',
        teachingStyleAcademic: 'أسلوب الشرح: أكاديمي ورسمي',
        uploadDocLabel: '<i class="fa-solid fa-file-arrow-up"></i> رفع ملف (RAG)',
        uploadNowBtn: 'رفع الآن',
        downloadChatBtn: '<i class="fa-solid fa-file-pdf"></i> تحميل المحادثة (PDF)',
        newChatBtn: '<i class="fa-solid fa-rotate-right"></i> محادثة جديدة',
        logoutBtn: '<i class="fa-solid fa-door-open"></i> خروج',
        smartTutorHeader: '<i class="fa-solid fa-robot"></i> المعلم الذكي',
        sessionStatusActive: 'محادثة نشطة',
        sessionStatusReadOnly: 'للقراءة فقط',
        chatInputPlaceholder: 'تحدث مع معلمك الذكي...',
        noTopics: 'لم يتم إتقان أي موضوع بعد',
        noHistory: 'لا توجد محادثات سابقة.',
        serverError: 'حدث خطأ غير متوقع في الخادم. يرجى المحاولة لاحقاً.',
        connectionError: 'عذراً، حدث خطأ أثناء الاتصال بالخادم.',
        uploadSuccess: 'تم رفع الملف بنجاح! يتم الآن تحديث قاعدة المعرفة.',
        uploadError: 'حدث خطأ أثناء الرفع.',
        downloadError: 'حدث خطأ أثناء تحميل الملف.',
        noActiveChat: 'لا توجد محادثة نشطة لتحميلها.',
        deleteConfirm: 'هل أنت متأكد من حذف هذه المحادثة؟',
        messages: 'رسالة',
        chat: 'محادثة',
        downloadSuccess: 'تم تحميل الملف بنجاح!',
        preparingPDF: 'جاري تحضير ملف PDF...',
        uploadingFile: 'جاري رفع الملف...',
        academicIdLabel: 'الرقم الأكاديمي: ',
        levelBeginner: '🌱 مبتدئ',
        levelIntermediate: '🌱 متوسط',
        levelAdvanced: '🌱 متقدم',
        levelExpert: '🌱 خبير',
        uploadHint: 'PDF, TXT, DOCX, PPTX, CSV - حد أقصى 10MB',
        youtubePlaceholder: 'رابط فيديو يوتيوب...',
        youtubeUploadBtn: '<i class="fa-brands fa-youtube"></i> تحميل نص الفيديو',
        youtubeProcessing: 'جاري تحميل نص الفيديو...',
        youtubeSuccess: 'تم تحميل نص الفيديو بنجاح! تم إضافته لقاعدة معرفتك الخاصة.',
        youtubeError: 'حدث خطأ أثناء تحميل نص الفيديو.',
        youtubeEmpty: 'يرجى إدخال رابط فيديو يوتيوب صالح.',
        manageFilesBtn: '<i class="fa-solid fa-folder-open"></i> إدارة ملفاتي',
        manageFilesTitle: '📂 إدارة ملفاتي',
        loadingFiles: 'جاري التحميل...',
        noFilesFound: 'لا توجد ملفات في قاعدة المعرفة الخاصة بك.',
        deleteConfirmTitle: 'حذف الملف',
        fileDeletedMsg: 'تم حذف الملف بنجاح!',
        deleteBtn: 'حذف',
        welcome: 'مرحباً بك! أنا معلمك الذكي هنا لمساعدتك في تعلم الذكاء الاصطناعي. كيف يمكنني مساعدتك اليوم؟'
    },
    en: {
        appTitle: '<i class="fa-solid fa-graduation-cap"></i> AI Tutor Pro',
        loginTab: 'Login',
        signupTab: 'Sign Up',
        loginIdPlaceholder: 'Academic ID (9 digits)',
        loginPwdPlaceholder: 'Password',
        loginBtn: 'Login',
        signupNamePlaceholder: 'Full Name',
        signupIdPlaceholder: 'Academic ID (9 digits)',
        signupPwdPlaceholder: 'Password',
        signupBtn: 'Sign Up',
        academicIdCaption: 'Academic ID',
        scoreLabel: '🎯 Score:',
        streakLabel: '🔥 Streak: ',
        masteredTopicsHeader: '✅ Mastered Topics',
        chatHistoryHeader: '📜 Chat History',
        teachingStyleNormal: 'Teaching Style: Normal',
        teachingStyleSimple: 'Teaching Style: Very Simple',
        teachingStyleAcademic: 'Teaching Style: Academic & Formal',
        uploadDocLabel: '<i class="fa-solid fa-file-arrow-up"></i> Upload File (RAG)',
        uploadNowBtn: 'Upload Now',
        downloadChatBtn: '<i class="fa-solid fa-file-pdf"></i> Download Chat (PDF)',
        newChatBtn: '<i class="fa-solid fa-rotate-right"></i> New Chat',
        logoutBtn: '<i class="fa-solid fa-door-open"></i> Logout',
        smartTutorHeader: '<i class="fa-solid fa-robot"></i> Smart Tutor',
        sessionStatusActive: 'Active Chat',
        sessionStatusReadOnly: 'Read Only',
        chatInputPlaceholder: 'Talk to your smart tutor...',
        noTopics: 'No topics mastered yet',
        noHistory: 'No previous chats.',
        serverError: 'Unexpected server error. Please try again later.',
        connectionError: 'Sorry, a connection error occurred.',
        uploadSuccess: 'File uploaded successfully! Knowledge base is updating.',
        uploadError: 'An error occurred while uploading.',
        downloadError: 'An error occurred while downloading the file.',
        noActiveChat: 'No active chat to download.',
        deleteConfirm: 'Are you sure you want to delete this chat?',
        messages: 'messages',
        chat: 'Chat',
        downloadSuccess: 'File downloaded successfully!',
        preparingPDF: 'Preparing PDF...',
        uploadingFile: 'Uploading file...',
        academicIdLabel: 'Academic ID: ',
        levelBeginner: '🌱 Beginner',
        levelIntermediate: '🌱 Intermediate',
        levelAdvanced: '🌱 Advanced',
        levelExpert: '🌱 Expert',
        uploadHint: 'PDF, TXT, DOCX, PPTX, CSV - Max 10MB',
        youtubePlaceholder: 'YouTube video link...',
        youtubeUploadBtn: '<i class="fa-brands fa-youtube"></i> Load Video Transcript',
        youtubeProcessing: 'Loading video transcript...',
        youtubeSuccess: 'Video transcript loaded successfully! Added to your personal knowledge base.',
        youtubeError: 'An error occurred while loading the video transcript.',
        youtubeEmpty: 'Please enter a valid YouTube video link.',
        manageFilesBtn: '<i class="fa-solid fa-folder-open"></i> Manage My Files',
        manageFilesTitle: '📂 Manage My Files',
        loadingFiles: 'Loading...',
        noFilesFound: 'No files found in your personal knowledge base.',
        deleteConfirmTitle: 'Delete File',
        fileDeletedMsg: 'File deleted successfully!',
        deleteBtn: 'Delete',
        welcome: "Welcome! I'm your AI tutor here to help you learn Artificial Intelligence. How can I help you today?"
    }
};

function t(key) {
    return translations[uiLang][key] || translations['ar'][key] || key;
}

// Translate Level Names
function getTranslatedLevel(levelStr) {
    if (!levelStr) return '';
    const clean = levelStr.replace(/[^a-zA-Z0-9\u0600-\u06ff\s]/g, '').trim();
    if (clean.includes('مبتدئ') || clean.toLowerCase().includes('beginner')) {
        return t('levelBeginner');
    } else if (clean.includes('متوسط') || clean.toLowerCase().includes('intermediate')) {
        return t('levelIntermediate');
    } else if (clean.includes('متقدم') || clean.toLowerCase().includes('advanced')) {
        return t('levelAdvanced');
    } else if (clean.includes('خبير') || clean.toLowerCase().includes('expert')) {
        return t('levelExpert');
    }
    return levelStr;
}

// DOM Elements
const authPage = document.getElementById('auth-page');
const appPage = document.getElementById('app-page');
const overlay = document.getElementById('loading-overlay');
const chatContainer = document.getElementById('chat-container');
const chatInput = document.getElementById('chat-input');
const sendBtn = document.getElementById('send-btn');
const sessionStatus = document.getElementById('session-status');

// Init
window.onload = () => {
    applyLanguage();
    if (token) {
        showApp();
    } else {
        showAuth();
    }
};

// Language Toggle
function applyLanguage() {
    const langSelect = document.getElementById('lang-select');
    if (langSelect) langSelect.value = uiLang;
    
    // Set Document Direction and Lang
    document.documentElement.dir = uiLang === 'ar' ? 'rtl' : 'ltr';
    document.documentElement.lang = uiLang;
    
    // Translate static texts
    document.querySelectorAll('[data-i18n]').forEach(el => {
        const key = el.getAttribute('data-i18n');
        el.innerHTML = t(key);
    });
    
    // Translate placeholders
    document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
        const key = el.getAttribute('data-i18n-placeholder');
        el.placeholder = t(key);
    });
    
    // Update Chat Input Placeholder
    if (chatInput) chatInput.placeholder = t('chatInputPlaceholder');
    
    // Update active session badge
    if (sessionStatus) {
        sessionStatus.innerText = isReadOnly ? t('sessionStatusReadOnly') : t('sessionStatusActive');
    }
    
    // Update academic ID prefix
    const acIdEl = document.getElementById('academic-id');
    if (acIdEl && academicId) {
        acIdEl.innerText = `${t('academicIdLabel')}${academicId}`;
    }
}

function switchLanguage(lang) {
    uiLang = lang;
    localStorage.setItem('uiLang', lang);
    applyLanguage();
    if (token) {
        loadProfile();
        loadSessions();
    }
}

// UI Navigation
function showAuth() {
    authPage.classList.add('active');
    appPage.classList.remove('active');
}

function showApp() {
    authPage.classList.remove('active');
    appPage.classList.add('active');
    
    if (userName) {
        document.getElementById('user-name').innerText = `👤 ${userName}`;
    }
    if (academicId) {
        document.getElementById('academic-id').innerText = `${t('academicIdLabel')}${academicId}`;
    }
    
    loadProfile();
    loadSessions();
    startNewSession();
}

function switchAuthTab(tab, event) {
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.auth-form').forEach(f => f.classList.remove('active'));
    
    const btn = event ? event.target : document.querySelector(`.tab-btn[onclick*="${tab}"]`);
    if (btn) btn.classList.add('active');
    document.getElementById(`${tab}-form`).classList.add('active');
}

function showLoading() { overlay.classList.remove('hidden'); }
function hideLoading() { overlay.classList.add('hidden'); }

// Password Toggle
function togglePassword(inputId, iconElement) {
    const input = document.getElementById(inputId);
    if (input.type === "password") {
        input.type = "text";
        iconElement.classList.remove("fa-eye");
        iconElement.classList.add("fa-eye-slash");
    } else {
        input.type = "password";
        iconElement.classList.remove("fa-eye-slash");
        iconElement.classList.add("fa-eye");
    }
}

// Auth API
async function handleLogin(e) {
    e.preventDefault();
    const id = document.getElementById('login-id').value;
    const pwd = document.getElementById('login-pwd').value;
    const errDiv = document.getElementById('login-error');
    
    showLoading();
    try {
        const formData = new URLSearchParams();
        formData.append('username', id);
        formData.append('password', pwd);

        const res = await fetch(`${API_BASE}/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
            body: formData
        });
        
        let data;
        try {
            data = await res.json();
        } catch(e) {
            throw new Error(t('serverError'));
        }

        if (!res.ok) throw new Error(data.detail || 'Login failed');
        
        token = data.access_token;
        userName = data.user_name;
        academicId = data.academic_id;
        sessionStorage.setItem('token', token);
        sessionStorage.setItem('userName', userName);
        sessionStorage.setItem('academicId', academicId);
        showApp();
    } catch (err) {
        errDiv.innerText = err.message;
    } finally {
        hideLoading();
    }
}

async function handleSignup(e) {
    e.preventDefault();
    const name = document.getElementById('signup-name').value;
    const id = document.getElementById('signup-id').value;
    const pwd = document.getElementById('signup-pwd').value;
    const errDiv = document.getElementById('signup-error');
    
    showLoading();
    try {
        const res = await fetch(`${API_BASE}/auth/signup`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, academic_id: id, password: pwd })
        });
        
        let data;
        try {
            data = await res.json();
        } catch(e) {
            throw new Error(t('serverError'));
        }

        if (!res.ok) throw new Error(data.detail || 'Signup failed');
        
        token = data.access_token;
        userName = data.user_name;
        academicId = data.academic_id;
        sessionStorage.setItem('token', token);
        sessionStorage.setItem('userName', userName);
        sessionStorage.setItem('academicId', academicId);
        showApp();
    } catch (err) {
        errDiv.innerText = err.message;
    } finally {
        hideLoading();
    }
}

function logout() {
    sessionStorage.removeItem('token');
    sessionStorage.removeItem('userName');
    sessionStorage.removeItem('academicId');
    token = null;
    userName = null;
    academicId = null;
    showAuth();
}

// Profile API
async function loadProfile() {
    try {
        const res = await fetch(`${API_BASE}/profile`, {
            headers: { 'Authorization': `Bearer ${token}` }
        });
        if (res.status === 401) return logout();
        const data = await res.json();
        
        const p = data.profile;
        if (p && p.name) {
            userName = p.name;
            sessionStorage.setItem('userName', userName);
        }
        if (p && p.academic_id) {
            academicId = p.academic_id;
            sessionStorage.setItem('academicId', academicId);
        }
        
        document.getElementById('user-name').innerText = `👤 ${userName || ''}`;
        document.getElementById('academic-id').innerText = academicId ? `${t('academicIdLabel')}${academicId}` : t('academicIdCaption');
        document.getElementById('user-level').innerText = p ? getTranslatedLevel(p.student_level) : '';
        document.getElementById('user-score').innerText = p ? p.score : 0;
        
        const streakDiv = document.getElementById('user-streak');
        if (p && p.streak_count > 0) {
            streakDiv.style.display = 'flex';
            document.getElementById('streak-count-val').innerText = p.streak_count;
        } else {
            streakDiv.style.display = 'none';
        }

        const topicsList = document.getElementById('mastered-topics');
        topicsList.innerHTML = '';
        if (p && p.mastered_topics && p.mastered_topics.length > 0) {
            p.mastered_topics.forEach(topic => {
                const li = document.createElement('li');
                li.innerHTML = `🏅 ${topic}`;
                topicsList.appendChild(li);
            });
        } else {
            topicsList.innerHTML = `<li class="caption" id="no-topics-msg" data-i18n="noTopics">${t('noTopics')}</li>`;
        }
    } catch (err) {
        console.error("Failed to load profile", err);
    }
}

// Chat Sessions API
async function loadSessions() {
    try {
        const res = await fetch(`${API_BASE}/chat/sessions`, {
            headers: { 'Authorization': `Bearer ${token}` }
        });
        const sessions = await res.json();
        const list = document.getElementById('chat-history-list');
        list.innerHTML = '';
        
        if (sessions.length === 0) {
            list.innerHTML = `<span class="caption" data-i18n="noHistory">${t('noHistory')}</span>`;
            return;
        }
        
        sessions.forEach(s => {
            const wrapper = document.createElement('div');
            wrapper.className = 'history-item';
            
            const btn = document.createElement('button');
            btn.className = `history-btn ${currentSessionId === s.session_id ? 'active' : ''}`;
            btn.innerText = `${t('chat')} (${s.msg_count} ${t('messages')}) - ${s.last_msg_time}`;
            btn.onclick = () => loadSessionMessages(s.session_id);
            
            const delBtn = document.createElement('button');
            delBtn.className = 'history-del-btn';
            delBtn.innerHTML = '<i class="fa-solid fa-trash-can"></i>';
            delBtn.onclick = (e) => {
                e.stopPropagation();
                deleteSession(s.session_id);
            };
            
            wrapper.appendChild(btn);
            wrapper.appendChild(delBtn);
            list.appendChild(wrapper);
        });
    } catch (err) {
        console.error("Failed to load sessions", err);
    }
}

async function deleteSession(sessionId) {
    if (!confirm(t('deleteConfirm'))) return;
    
    try {
        await fetch(`${API_BASE}/chat/session/${sessionId}`, {
            method: 'DELETE',
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (currentSessionId === sessionId) {
            startNewSession();
        }
        loadSessions();
    } catch(err) {
        console.error("Failed to delete session", err);
    }
}

function startNewSession() {
    currentSessionId = null;
    activeTopic = null;
    quizPending = false;
    quizTopic = "";
    lastQuizQuestion = "";
    isReadOnly = false;
    chatContainer.innerHTML = '';
    
    sessionStatus.innerText = t('sessionStatusActive');
    sessionStatus.className = "status-badge";
    chatInput.disabled = false;
    sendBtn.disabled = false;
    chatInput.placeholder = t('chatInputPlaceholder');
    
    appendMessage("assistant", t('welcome'));
    loadSessions();
}

async function loadSessionMessages(sessionId) {
    try {
        const res = await fetch(`${API_BASE}/chat/session/${sessionId}`, {
            headers: { 'Authorization': `Bearer ${token}` }
        });
        const msgs = await res.json();
        
        currentSessionId = sessionId;
        isReadOnly = true;
        chatContainer.innerHTML = '';
        
        sessionStatus.innerText = t('sessionStatusReadOnly');
        sessionStatus.className = "status-badge readonly";
        chatInput.disabled = true;
        sendBtn.disabled = true;
        
        msgs.forEach(m => appendMessage(m.role, m.content));
        loadSessions();
    } catch (err) {
        console.error("Failed to load messages", err);
    }
}

// Chat Interactions
function appendMessage(role, content) {
    const div = document.createElement('div');
    div.className = `message ${role === 'user' ? 'user' : 'assistant'}`;
    
    if (role === 'assistant') {
        div.innerHTML = marked.parse(content);
    } else {
        div.innerText = content;
    }
    
    chatContainer.appendChild(div);
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

function showTyping() {
    const div = document.createElement('div');
    div.className = 'typing-indicator';
    div.id = 'typing-indicator';
    div.innerHTML = '<div class="typing-dot"></div><div class="typing-dot"></div><div class="typing-dot"></div>';
    chatContainer.appendChild(div);
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

// Fast removal helper
function hideTyping() {
    const ind = document.getElementById('typing-indicator');
    if (ind) ind.remove();
}

async function sendMessage(e) {
    e.preventDefault();
    if (isReadOnly) return;
    
    const text = chatInput.value.trim();
    if (!text) return;
    
    chatInput.value = '';
    appendMessage('user', text);
    showTyping();
    chatInput.disabled = true;
    sendBtn.disabled = true;
    
    try {
        const reqData = {
            query: text,
            session_id: currentSessionId,
            active_topic: activeTopic,
            quiz_pending: quizPending,
            quiz_topic: quizTopic,
            last_quiz_question: lastQuizQuestion
        };
        
        const res = await fetch(`${API_BASE}/chat/send`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify(reqData)
        });
        
        if (res.status === 401) return logout();
        const data = await res.json();
        
        hideTyping();
        appendMessage('assistant', data.answer);
        
        // Update State
        currentSessionId = data.session_id;
        activeTopic = data.active_topic;
        quizPending = data.quiz_pending;
        quizTopic = data.quiz_topic;
        lastQuizQuestion = data.last_quiz_question;
        
        if (data.score_change > 0) {
            loadProfile();
        }
        
    } catch (err) {
        hideTyping();
        appendMessage('assistant', t('connectionError'));
        console.error(err);
    } finally {
        chatInput.disabled = false;
        sendBtn.disabled = false;
        chatInput.focus();
        loadSessions();
    }
}

// Toast Notification System
let toastTimer = null;

function showToast(message, type = 'info', duration = 4000) {
    const toast = document.getElementById('toast');
    const icon = document.getElementById('toast-icon');
    const text = document.getElementById('toast-text');
    const progress = document.getElementById('toast-progress');
    
    if (toastTimer) clearTimeout(toastTimer);
    
    const icons = {
        success: 'fa-solid fa-circle-check',
        error: 'fa-solid fa-circle-xmark',
        info: 'fa-solid fa-circle-info',
        loading: 'fa-solid fa-spinner fa-spin'
    };
    
    icon.className = icons[type] || icons.info;
    text.innerText = message;
    toast.className = `toast show ${type}`;
    
    if (type !== 'loading' && duration > 0) {
        progress.style.transition = 'none';
        progress.style.width = '100%';
        setTimeout(() => {
            progress.style.transition = `width ${duration}ms linear`;
            progress.style.width = '0%';
        }, 50);
        
        toastTimer = setTimeout(() => {
            toast.className = 'toast hidden';
        }, duration);
    }
}

function hideToast() {
    const toast = document.getElementById('toast');
    toast.className = 'toast hidden';
    if (toastTimer) clearTimeout(toastTimer);
}

// Features Handlers
async function handleUpload(e) {
    e.preventDefault();
    const fileInput = document.getElementById('doc-upload');
    if (!fileInput.files.length) return;
    
    const fileName = fileInput.files[0].name;
    const formData = new FormData();
    formData.append("file", fileInput.files[0]);
    
    showToast(t('uploadingFile'), 'loading', 0);
    
    try {
        const res = await fetch(`${API_BASE}/chat/upload`, {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${token}` },
            body: formData
        });
        if (res.ok) {
            showToast(t('uploadSuccess'), 'success', 5000);
            document.getElementById('upload-btn').style.display = 'none';
            fileInput.value = '';
            if (typeof filesModal !== 'undefined' && !filesModal.classList.contains('hidden')) {
                loadUserFiles();
            }
        } else {
            let detail = t('uploadError');
            try { const data = await res.json(); detail = data.detail || detail; } catch(e) {}
            showToast(detail, 'error', 5000);
        }
    } catch(err) {
        showToast(t('uploadError'), 'error', 5000);
    }
}

function downloadPDF() {
    if (!currentSessionId) {
        showToast(t('noActiveChat'), 'error', 3000);
        return;
    }
    
    showToast(t('preparingPDF'), 'loading', 0);
    
    const url = `${API_BASE}/chat/session/${currentSessionId}/pdf`;
    
    fetch(url, { headers: { 'Authorization': `Bearer ${token}` } })
        .then(res => {
            if (!res.ok) throw new Error("Download failed");
            return res.blob();
        })
        .then(blob => {
            const a = document.createElement('a');
            a.href = window.URL.createObjectURL(blob);
            a.download = `chat_${currentSessionId.substring(0,8)}.pdf`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            showToast(t('downloadSuccess'), 'success', 3000);
        })
        .catch(err => {
            console.error(err);
            showToast(t('downloadError'), 'error', 4000);
        });
}



// User Files Management
const filesModal = document.getElementById('files-modal');

function openFilesModal() {
    filesModal.classList.remove('hidden');
    loadUserFiles();
}

function closeFilesModal() {
    filesModal.classList.add('hidden');
}

async function loadUserFiles() {
    const listDiv = document.getElementById('files-list');
    listDiv.innerHTML = `<div style="text-align: center; color: rgba(255,255,255,0.5);">${t('loadingFiles')}</div>`;
    
    try {
        const res = await fetch(`${API_BASE}/chat/files`, {
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (!res.ok) throw new Error("Failed to load files");
        const data = await res.json();
        
        listDiv.innerHTML = '';
        if (data.files && data.files.length > 0) {
            data.files.forEach(file => {
                const item = document.createElement('div');
                item.style.display = 'flex';
                item.style.justifyContent = 'space-between';
                item.style.alignItems = 'center';
                item.style.padding = '10px';
                item.style.background = 'rgba(255,255,255,0.05)';
                item.style.borderRadius = '8px';
                
                let icon = 'fa-file';
                let color = 'white';
                if (file.type === 'pdf') { icon = 'fa-file-pdf'; color = '#ef4444'; }
                else if (file.type === 'youtube') { icon = 'fa-youtube'; color = '#ef4444'; }
                else if (file.type === 'csv') { icon = 'fa-file-csv'; color = '#10b981'; }
                else if (file.type === 'pptx') { icon = 'fa-file-powerpoint'; color = '#f97316'; }
                else if (file.type === 'docx') { icon = 'fa-file-word'; color = '#3b82f6'; }
                else if (file.type === 'txt') { icon = 'fa-file-lines'; color = '#9ca3af'; }
                
                const escapedSource = file.source.replace(/\\/g, '\\\\').replace(/'/g, "\\'");
                item.innerHTML = `
                    <div style="display: flex; align-items: center; gap: 10px; overflow: hidden; flex: 1; padding-right: 10px;">
                        <i class="fa-solid ${icon}" style="color: ${color}; font-size: 1.2rem; flex-shrink: 0;"></i>
                        <span style="white-space: nowrap; overflow: hidden; text-overflow: ellipsis; direction: ltr; text-align: left;" title="${file.display_name}">${file.display_name}</span>
                    </div>
                    <button class="action-btn danger" onclick="deleteUserFile('${escapedSource}')" style="padding: 5px 10px; font-size: 0.8rem; margin-top: 0; flex-shrink: 0; min-width: max-content; width: auto;">
                        <i class="fa-solid fa-trash"></i> ${t('deleteBtn')}
                    </button>
                `;
                listDiv.appendChild(item);
            });
        } else {
            listDiv.innerHTML = `<div style="text-align: center; color: rgba(255,255,255,0.5);">${t('noFilesFound')}</div>`;
        }
    } catch(err) {
        listDiv.innerHTML = `<div style="text-align: center; color: #ef4444;">${t('serverError')}</div>`;
    }
}

async function deleteUserFile(source) {
    if (!confirm(t('deleteConfirmTitle') + "?")) return;
    
    showToast(t('loadingFiles'), 'loading', 0);
    try {
        const res = await fetch(`${API_BASE}/chat/files`, {
            method: 'DELETE',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify({ source })
        });
        
        if (res.ok) {
            showToast(t('fileDeletedMsg'), 'success', 3000);
            loadUserFiles(); // Refresh list
        } else {
            const data = await res.json();
            showToast(data.detail || t('serverError'), 'error', 3000);
        }
    } catch(err) {
        showToast(t('serverError'), 'error', 3000);
    }
}
