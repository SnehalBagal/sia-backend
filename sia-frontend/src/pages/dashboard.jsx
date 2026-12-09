import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import axios from "axios";
import Sidebar from "../components/Sidebar";
import Confetti from "react-confetti";




export default function Dashboard() {
  const navigate = useNavigate();

  const [tasks, setTasks] = useState([]);
  const role = localStorage.getItem("role");

  useEffect(() => {
    const token = localStorage.getItem("token");

    if (!token) {
      navigate("/");
      return;
    }

    fetchTasks();
    fetchFileUploadNotifications();
  }, []);

  const fetchTasks = async () => {
    try {
      const res = await axios.get(
        "https://sia-backend-khcp.onrender.com/tasks"
      );

      if (Array.isArray(res.data)) {
  setTasks(res.data);
} else {
  setTasks([]);
}

    } catch (err) {
      console.log(err);
    }
  };

  const totalTasks = tasks.length;

  const pendingTasks = Array.isArray(tasks)
  ? tasks.filter(
      (task) => task.status === "Pending"
    ).length
  : 0;

const progressTasks = Array.isArray(tasks)
  ? tasks.filter(
      (task) => task.status === "In Progress"
    ).length
  : 0;

const completedTasks = Array.isArray(tasks)
  ? tasks.filter(
      (task) => task.status === "Completed"
    ).length
  : 0;



const [popupEvents, setPopupEvents] = useState([]);
const [showEventPopup, setShowEventPopup] = useState(false);
useEffect(() => {
  fetchPopupEvents();
}, []);

const fetchPopupEvents = async () => {
  try {
    const username = localStorage.getItem("username");

    const res = await axios.get(
      "https://sia-backend-khcp.onrender.com/popup-events/" +
        username
    );

    if (res.data.length > 0) {
      setPopupEvents(res.data);
      setShowEventPopup(true);
    }

  } catch (err) {
    console.log(err);
  }
};

const [fileNotifications, setFileNotifications] = useState([]);
const [showFilePopup, setShowFilePopup] = useState(false);

const fetchFileUploadNotifications = async () => {
  try {
    const token = localStorage.getItem("token");

    const res = await axios.get(
      "https://sia-backend-khcp.onrender.com/file-upload-notifications",
      {
        headers: {
          Authorization: `Bearer ${token}`
        }
      }
    );

    if (Array.isArray(res.data) && res.data.length > 0) {
      setFileNotifications(res.data);
      setShowFilePopup(true);
    }
  } catch (err) {
    console.log("File notification error:", err);
  }
};



  return (
    <div>
      <Sidebar />


      {showFilePopup && fileNotifications.length > 0 && (
        <div
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(0,0,0,0.55)",
            display: "flex",
            justifyContent: "center",
            alignItems: "center",
            zIndex: 10000
          }}
        >
          <div
            style={{
              background: "white",
              padding: "30px",
              borderRadius: "12px",
              width: "450px",
              maxWidth: "90%",
              boxShadow: "0 10px 30px rgba(0,0,0,0.3)"
            }}
          >
            <h2>📁 New Files Uploaded</h2>

            <p>New files have been uploaded to the SIA Google Drive folder.</p>

            {fileNotifications.map((item) => (
              <div
                key={item.id}
                style={{
                  borderBottom: "1px solid #ddd",
                  padding: "12px 0"
                }}
              >
                <strong>File:</strong> {item.filename}
                <br />
                <strong>Uploaded by:</strong> {item.uploaded_by}
              </div>
            ))}

            <button
              onClick={async () => {
                try {
                  const token = localStorage.getItem("token");

                  for (const item of fileNotifications) {
                    await axios.post(
                      `https://sia-backend-khcp.onrender.com/file-upload-notifications/${item.id}/seen`,
                    {},
                      {
                        headers: {
                          Authorization: `Bearer ${token}`
                        }
                      }
                    );
                  }

                  setShowFilePopup(false);
                  setFileNotifications([]);
                } catch (err) {
                  console.error("Could not mark notifications as seen:", err);
                  alert("Unable to close notifications. Please try again.");
                }
              }}
              style={{
                marginTop: "20px",
                width: "100%",
                padding: "12px",
                background: "#2563eb",
                color: "white",
                border: "none",
                borderRadius: "8px",
                cursor: "pointer"
              }}
            >
              Close
            </button>
          </div>
        </div>
      )}


      {showEventPopup && popupEvents.length > 0 && (
  <div
    style={{
      position: "fixed",
      top: 0,
      left: 0,
      width: "100%",
      height: "100%",
      background: "rgba(0,0,0,0.4)",
      display: "flex",
      justifyContent: "center",
      alignItems: "center",
      zIndex: 9999
    }}
  >
    <div
      style={{
        background: "white",
        width: "420px",
        borderRadius: "12px",
        padding: "25px",
        boxShadow: "0 10px 30px rgba(0,0,0,0.3)"
      }}
    >
      {popupEvents.map((event) => (
        <div key={event.id}>
          {event.event_type === "Birthday" ? (
            <div
              style={{
                background:
                  "linear-gradient(135deg, #ff9a9e, #fad0c4, #fbc2eb)",
                borderRadius: "20px",
                padding: "30px",
                color: "#333"
              }}
            >
              <Confetti
                recycle={false}
                numberOfPieces={350}
                width={window.innerWidth}
                height={window.innerHeight}
              />

              <h1 style={{ marginBottom: "10px" }}>
                🎉 HAPPY BIRTHDAY 🎉
              </h1>

              <h2 style={{ marginBottom: "15px" }}>
                🎂 {event.title} 🎂
              </h2>

              <p style={{ fontSize: "18px", lineHeight: 1.6 }}>
                Wishing you a wonderful birthday filled with happiness,
                success, and lots of joy!
              </p>

              <div style={{ fontSize: "45px", marginTop: "20px" }}>
                🎂 🎁 🎉 🥳 🎈 🎊
              </div>
            </div>
          ) : (
            <div
              style={{
                textAlign: "left",
                padding: "20px"
              }}
            >
              <h2 style={{ textAlign: "center" }}>
                {event.event_type}
              </h2>

              <h3 style={{ textAlign: "center" }}>
                {event.title}
              </h3>

              <p style={{ marginTop: "15px" }}>
                {event.description}
              </p>

              <p
                style={{
                  marginTop: "10px",
                  fontSize: "14px",
                  color: "#555",
                  textAlign: "center"
                }}
              >
                📅 {event.event_date}
              </p>
            </div>
          )}
        </div>
      ))}

      

      <button
        onClick={async () => {
          const username = localStorage.getItem("username");

          for (const event of popupEvents) {
            await axios.post(
              "https://sia-backend-khcp.onrender.com/events/" +
                event.id +
                "/seen/" +
                username
            );
          }

          setShowEventPopup(false);
        }}
        style={{
          marginTop: "20px",
          width: "100%",
          padding: "10px",
          background: "#2563eb",
          color: "white",
          border: "none",
          borderRadius: "8px",
          cursor: "pointer"
        }}
      >
        🎉 Close Greeting
      </button>
    </div>
  </div>
)}

      <div style={{ marginLeft: "260px", padding: "40px" }}>
        <h1>SIA Dashboard</h1>
        <p>Welcome to your office task management system.</p>

        <div style={{ display: "flex", gap: "20px", marginTop: "30px" }}>
          <div style={{ padding: "25px", border: "1px solid #ddd", borderRadius: "12px", width: "200px" }}>
            <h3>Total Tasks</h3>
            <h1>{totalTasks}</h1>
          </div>

          

          <div style={{ padding: "25px", border: "1px solid #ddd", borderRadius: "12px", width: "200px" }}>
            <h3>Pending</h3>
            <h1>{pendingTasks}</h1>
          </div>

          <div style={{ padding: "25px", border: "1px solid #ddd", borderRadius: "12px", width: "200px" }}>
            <h3>In Progress</h3>
            <h1>{progressTasks}</h1>
          </div>

          <div style={{ padding: "25px", border: "1px solid #ddd", borderRadius: "12px", width: "200px" }}>
            <h3>Completed</h3>
            <h1>{completedTasks}</h1>
          </div>
        </div>
      </div>
    </div>
  );
}
