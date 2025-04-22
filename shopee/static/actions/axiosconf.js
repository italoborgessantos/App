

const api = axios.create({
  baseURL: "http://localhost:5000/", // ou sua URL da AWS
  timeout: 5000,
  headers: {
    "Content-Type": "application/json",
  },
});

export default api;