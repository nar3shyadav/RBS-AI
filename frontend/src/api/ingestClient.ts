import axios from "axios";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:4000";

const apiClient = axios.create({
    baseURL: API_BASE,
});

// Inject JWT
apiClient.interceptors.request.use((config) => {
    const token = sessionStorage.getItem("rbsai_token");
    if (token) {
        config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
});

export const uploadFile = async (file: File, roles: string[] = ["AGENT", "MANAGER", "ADMIN"]) => {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("roles", roles.join(","));

    const response = await apiClient.post("/ingest/upload", formData, {
        headers: {
            "Content-Type": "multipart/form-data",
        },
    });
    return response.data;
};

export const triggerSync = async () => {
    const response = await apiClient.post("/ingest/sync");
    return response.data;
};
