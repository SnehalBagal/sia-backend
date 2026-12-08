
import axios from "axios";

const API = axios.create({
    baseURL: import.meta.env.DEV
        ? "http://127.0.0.1:8000"
        : "https://sia-backend-khcp.onrender.com"
});

export default API;
