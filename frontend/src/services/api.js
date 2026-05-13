import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000';

const api = axios.create({
    baseURL: API_BASE_URL,
});

// Interceptor to attach JWT token
api.interceptors.request.use((config) => {
    const token = localStorage.getItem('token');
    if (token) {
        config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
});

export const authService = {
    seed: () => api.post('/seed-data'),
    login: async (username, password) => {
        const formData = new FormData();
        formData.append('username', username);
        formData.append('password', password);
        const response = await api.post('/auth/login', formData);
        if (response.data.access_token) {
            localStorage.setItem('token', response.data.access_token);
            localStorage.setItem('role', response.data.role);
        }
        return response.data;
    },
    register: async (data) => {
        const formData = new FormData();
        Object.keys(data).forEach(key => {
            if (data[key] !== '' && data[key] !== undefined && data[key] !== null) {
                formData.append(key, data[key]);
            }
        });
        return await api.post('/auth/register', formData);
    },
    logout: () => {
        localStorage.removeItem('token');
        localStorage.removeItem('role');
    }
};

export const institutionService = {
    approve: (id) => api.post(`/institution/approve/${id}`),
    getApproved: () => api.get('/institution/approved'),
    getPending: () => api.get('/institution/pending'),
};

export const stakeholderService = {
    getPending: () => api.get('/stakeholder/pending'),
    approve: (id) => api.post(`/stakeholder/approve/${id}`),
    reject: (id) => api.post(`/stakeholder/reject/${id}`),
};

export const hostelService = {
    create: (data) => {
        const formData = new FormData();
        Object.keys(data).forEach(key => formData.append(key, data[key]));
        return api.post('/hostel/create', formData);
    },
    getDashboard: (hostelId) => api.get(`/dashboard/${hostelId}`),
    getByInstitution: (institutionId) => api.get(`/hostel/by-institution/${institutionId}`),
};

export const mlService = {
    predict: (data) => api.post('/ml/predict', null, { params: data }),
    submitActual: (data) => api.post('/ml/actual', null, { params: data }),
    getPending: (hostelId) => api.get(`/ml/pending/${hostelId}`),
    trainInitial: (hostelId, file, useSample = false) => {
        const formData = new FormData();
        if (file) formData.append('file', file);
        formData.append('use_sample', useSample);
        return api.post(`/ml/train-initial?hostel_id=${hostelId}`, formData, {
            headers: { 'Content-Type': 'multipart/form-data' }
        });
    }
};

export const redistributionService = {
    pendingVerification: () => api.get('/redistribution/pending-verification'),
    verify: (entryId, approve) => api.post(`/redistribution/verify/${entryId}`, null, { params: { approve } }),
    available: () => api.get('/redistribution/available'),
    claim: (entryId) => api.post(`/redistribution/claim/${entryId}`),
};

export const wasteService = {
    summary: () => api.get('/waste/summary'),
    requestPickup: (wasteId) => api.post(`/waste/request-pickup/${wasteId}`),
};

export default api;
