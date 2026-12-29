import axios from 'axios';

const api = axios.create({
  // The default works with Vite's development proxy and same-origin deployments.
  // Deployments with a separately hosted API can set VITE_API_BASE_URL.
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('careerpath_token') ||
                localStorage.getItem('careerrag_token') ||
                localStorage.getItem('access_token');
  if (token) {
    config._requestToken = token;
    if (config.headers && typeof config.headers.set === 'function') {
      config.headers.set('Authorization', `Bearer ${token}`);
    } else {
      config.headers = config.headers || {};
      config.headers['Authorization'] = `Bearer ${token}`;
    }
  }
  return config;
}, (error) => {
  return Promise.reject(error);
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      const currentToken = localStorage.getItem('careerpath_token') ||
                           localStorage.getItem('careerrag_token') ||
                           localStorage.getItem('access_token');
      const requestToken = error.config?._requestToken;

      // Only remove token if the request that failed with 401 was sent with the CURRENT token.
      // Avoids stale background 401 errors from wiping a newly set valid session token.
      if (requestToken && currentToken && requestToken === currentToken) {
        localStorage.removeItem('careerpath_token');
        localStorage.removeItem('careerrag_token');
        if (window.location.pathname !== '/login' && window.location.pathname !== '/register') {
          window.location.href = '/login';
        }
      }
    }
    return Promise.reject(error);
  }
);

export default api;
