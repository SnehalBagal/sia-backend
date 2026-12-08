import { useNavigate } from "react-router-dom";
import API from "../api";
import { useState } from "react";

export default function Login() {

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);

  const navigate = useNavigate();

  
  const login = async () => {
    if (!username.trim() || !password) {
      alert("Please enter username and password");
      return;
    } 

    try {
      const res = await API.post("/login", {
        username: username.trim(),
        password
      });

      if (!res.data || !res.data.access_token) {
        alert("Login Failed");
        return;
      }

      // Save authentication information
      localStorage.setItem("token", res.data.access_token);
      localStorage.setItem("username", res.data.user);
      localStorage.setItem("role", res.data.role);

      // Record login time separately
      try {
        await API.post(
          `/login-time/${encodeURIComponent(res.data.user)}`
        );
        console.log("Login time recorded successfully");
      } catch (timeError) {
        console.error("Login time recording failed:", timeError);
        alert("Login successful, but login time could not be recorded.");
      }

      console.log("Login response:", res.data);
      navigate("/dashboard");

    } catch (err) {
      console.error("Login error:", err);

      localStorage.removeItem("token");
      localStorage.removeItem("username");
      localStorage.removeItem("role");

      if (err.response) {
        alert(err.response.data?.detail || "Invalid username or password");
      } else {
        alert("Unable to connect to server");
      }
    }
  };


  return (

    <div style={{ padding: "40px" }}>

      <h1>SIA Login</h1>

      <input
        placeholder="Username"
        value={username}
        onChange={(e) => setUsername(e.target.value)}
      />

      <br /><br />

      {/* Password + Eye Button */}

      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: "5px"
        }}
      >

        <input
          type={showPassword ? "text" : "password"}
          placeholder="Password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              login();
            }
          }}
        />

        <button
          type="button"
          onClick={() => setShowPassword(!showPassword)}
          style={{
            cursor: "pointer",
            padding: "5px 8px"
          }}
        >
          {showPassword ? "🙈" : "👁️"}
        </button>

      </div>

      <br />

      <button onClick={login}>
        Login
      </button>

    </div>
  );
}