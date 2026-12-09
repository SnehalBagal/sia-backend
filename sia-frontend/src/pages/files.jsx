import { useCallback, useEffect, useState } from "react";
import axios from "axios";
import Sidebar from "../components/Sidebar";

const API_URL = "https://sia-backend-khcp.onrender.com";

export default function Files() {
  const [file, setFile] = useState(null);
  const [files, setFiles] = useState([]);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");

  const authHeaders = () => ({
    Authorization: `Bearer ${localStorage.getItem("token")}`,
  });

  const fetchFiles = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await axios.get(`${API_URL}/files`, { headers: authHeaders() });
      setFiles(res.data);
    } catch (err) {
      console.error(err);
      setError(err.response?.data?.detail || "Unable to load files.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchFiles(); }, [fetchFiles]);

  const uploadFile = async () => {
    if (!file) return alert("Please select a file first.");
    const data = new FormData();
    data.append("file", file);
    setUploading(true);
    setError("");
    try {
      await axios.post(`${API_URL}/upload-file`, data, { headers: authHeaders() });
      alert("File uploaded successfully to Google Drive.");
      setFile(null);
      const picker = document.getElementById("sia-file-picker");
      if (picker) picker.value = "";
      await fetchFiles();
    } catch (err) {
      console.error(err);
      const msg = err.response?.data?.detail || "File upload failed.";
      setError(msg);
      alert(msg);
    } finally {
      setUploading(false);
    }
  };

  const downloadFile = async (id, filename) => {
    try {
      const res = await axios.get(`${API_URL}/download-file/${id}`, {
        headers: authHeaders(), responseType: "blob",
      });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      console.error(err);
      alert(err.response?.data?.detail || "Download failed.");
    }
  };

  const deleteFile = async (id, filename) => {
    if (!window.confirm(`Permanently delete "${filename}" from Google Drive?`)) return;
    try {
      await axios.delete(`${API_URL}/delete-file/${id}`, { headers: authHeaders() });
      alert("File deleted successfully.");
      await fetchFiles();
    } catch (err) {
      console.error(err);
      alert(err.response?.data?.detail || "Delete failed.");
    }
  };

  return (
    <div>
      <Sidebar />
      <div style={{ marginLeft: "240px", padding: "40px" }}>
        <h1>Files</h1>
        <p>Files are stored in the SIA Google Drive folder.</p>
        <div style={{ border: "1px solid #ddd", borderRadius: "10px", padding: "20px", marginTop: "20px" }}>
          <h3>Upload New File</h3>
          <input id="sia-file-picker" type="file"
            onChange={(e) => setFile(e.target.files?.[0] || null)} />
          {file && <p>Selected: <b>{file.name}</b> ({(file.size / 1024).toFixed(1)} KB)</p>}
          <button onClick={uploadFile} disabled={!file || uploading} style={{ marginTop: "12px" }}>
            {uploading ? "Uploading..." : "Upload File"}
          </button>
        </div>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: "35px" }}>
          <h2>Uploaded Files</h2>
          <button onClick={fetchFiles} disabled={loading}>{loading ? "Refreshing..." : "Refresh"}</button>
        </div>
        {error && <p style={{ color: "red" }}>{error}</p>}
        {loading ? <p>Loading files...</p> : files.length === 0 ? <p>No files uploaded yet.</p> :
          files.map((item) => (
            <div key={item.id} style={{ border: "1px solid #ddd", padding: "15px", marginTop: "15px", borderRadius: "10px" }}>
              <p><b>File:</b> {item.filename}</p>
              <p><b>Uploaded By:</b> {item.uploaded_by}</p>
              <p><b>Uploaded On:</b> {item.created_at ? new Date(item.created_at).toLocaleString() : "Not available"}</p>
              <button onClick={() => downloadFile(item.id, item.filename)} style={{ marginRight: "10px" }}>Download</button>
              <button onClick={() => deleteFile(item.id, item.filename)} style={{ color: "red" }}>Delete</button>
            </div>
          ))
        }
      </div>
    </div>
  );
}
