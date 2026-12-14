
import { Link } from "react-router-dom";
import { useState, useEffect } from "react";
import axios from "axios";

export default function Sidebar() {
  const role = localStorage.getItem("role");
  const username = localStorage.getItem("username");

  const [notificationCount, setNotificationCount] = useState(0);

  const logout = async () => {
    const token = localStorage.getItem("token");
    const username = localStorage.getItem("username");

    try {
      if (token && username) {
        await axios.put(
          `https://sia-backend-khcp.onrender.com/logout-time/${encodeURIComponent(username)}`,
          {},
          {
            headers: {
              Authorization: `Bearer ${token}`
            }
          }
        );
      }

      // Clear login only after attendance logout succeeds
      localStorage.removeItem("token");
      localStorage.removeItem("username");
      localStorage.removeItem("role");

      window.location.href = "/";
    } catch (err) {
      console.error("Attendance logout failed:", err);
      alert("Unable to record logout time. Please try again.");
    }
  };

  useEffect(() => {
    fetchNotificationCount();
  }, []);

  const fetchNotificationCount = async () => {
    try {
      const res = await axios.get(
        "https://sia-backend-khcp.onrender.com/notifications/" +
          username +
          "/unread-count"
      );

      setNotificationCount(res.data.count);
    } catch (err) {
      console.log(err);
    }
  };

  const linkStyle = {
    color: "white",
    textDecoration: "none",
    display: "block",
    padding: "2px 0"
  };

  return (
    <div
      style={{
        width: "220px",
        height: "100vh",
        height: "100dvh",
        background: "#111827",
        color: "white",
        padding: "20px",
        boxSizing: "border-box",
        position: "fixed",
        left: 0,
        top: 0,
        display: "flex",
        flexDirection: "column",
        overflow: "hidden",
        zIndex: 1000
      }}
    >
      {/* Sidebar Header */}
      <div style={{ flexShrink: 0 }}>
        <h2>SIA</h2>

        <p style={{ color: "white" }}>
          Logged in as: {username}
        </p>

        <hr />
      </div>

      {/* Scrollable Menu */}
      <div
        style={{
          display: "flex",
          flexDirection: "column",
          gap: "20px",
          marginTop: "20px",
          flex: 1,
          minHeight: 0,
          overflowY: "auto",
          overflowX: "hidden",
          paddingBottom: "15px"
        }}
      >
        <Link to="/dashboard" style={linkStyle}>
          Dashboard
        </Link>

        <Link to="/tasks" style={linkStyle}>
          Tasks
        </Link>

        <Link to="/create-task" style={linkStyle}>
          Create Task
        </Link>

        <Link to="/attendance" style={linkStyle}>
          Attendance
        </Link>

        <Link to="/kanban" style={linkStyle}>
          Kanban
        </Link>

        {role === "admin" && (
          <Link to="/employees" style={linkStyle}>
            Employees
          </Link>
        )}

        <Link to="/projects" style={linkStyle}>
          Projects
        </Link>

        <Link to="/notifications" style={linkStyle}>
          🔔 Notifications

          {notificationCount > 0 && (
            <span
              style={{
                background: "red",
                color: "white",
                borderRadius: "50%",
                padding: "2px 8px",
                marginLeft: "8px",
                fontSize: "12px"
              }}
            >
              {notificationCount}
            </span>
          )}
        </Link>

        <Link to="/send-notification" style={linkStyle}>
          Send Notification
        </Link>

        <Link to="/leave" style={linkStyle}>
          Leave Management
        </Link>

        <Link to="/expenses" style={linkStyle}>
          Expenses
        </Link>

        <Link to="/events" style={linkStyle}>
          Event
        </Link>

        <Link to="/project-handover" style={linkStyle}>
          Project Handover
        </Link>

        {/* Files placed immediately above Logout */}
        <Link
          to="/files"
          style={{
            ...linkStyle,
            fontWeight: "bold",
            padding: "8px 0"
          }}
        >
          📁 Files
        </Link>
      </div>

      {/* Logout stays at the bottom */}
      <div
        style={{
          flexShrink: 0,
          paddingTop: "12px",
          borderTop: "1px solid #374151"
        }}
      >
        <button
          onClick={logout}
          style={{
            padding: "10px",
            width: "100%",
            cursor: "pointer"
          }}
        >
          Logout
        </button>
      </div>
    </div>
  );
}
