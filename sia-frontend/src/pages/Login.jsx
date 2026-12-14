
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

      // Step 1: Authenticate user
      const res = await API.post("/login", {
        username: username.trim(),
        password
      });

      if (!res.data || !res.data.access_token) {
        alert("Login Failed");
        return;
      }

      // Step 2: Save authentication information
      const token = res.data.access_token;
      const loggedInUser = res.data.user;
      const role = res.data.role;

      localStorage.setItem("token", token);
      localStorage.setItem("username", loggedInUser);
      localStorage.setItem("role", role);

      console.log("LOGIN SUCCESS:", loggedInUser);

      // Step 3: Record attendance login time
      try {

        const attendanceResponse = await API.post(
          `/login-time/${encodeURIComponent(loggedInUser)}`,
          {},
          {
            headers: {
              Authorization: `Bearer ${token}`
            }
          }
        );

        console.log(
          "ATTENDANCE LOGIN RESPONSE:",
          attendanceResponse.data
        );

      } catch (timeError) {

        console.error(
          "ATTENDANCE LOGIN ERROR:",
          timeError.response?.data || timeError
        );

        alert(
          "Login successful, but attendance login time could not be recorded. Please contact admin."
        );
      }

      // Step 4: Navigate to dashboard
      navigate("/dashboard");

    } catch (err) {

      console.error("LOGIN ERROR:", err.response?.data || err);

      localStorage.removeItem("token");
      localStorage.removeItem("username");
      localStorage.removeItem("role");

      if (err.response) {
        alert(
          err.response.data?.detail ||
          "Invalid username or password"
        );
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
