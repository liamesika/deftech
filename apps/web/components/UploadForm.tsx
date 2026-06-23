"use client";

import { useEffect, useState } from "react";
import type { UploadMetadata } from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

export default function UploadForm() {
  const [file, setFile] = useState<File | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [uploads, setUploads] = useState<UploadMetadata[]>([]);
  const [isLoading, setIsLoading] = useState(false);

  const fetchUploads = async () => {
    setIsLoading(true);
    try {
      const response = await fetch(`${API_BASE}/uploads`);
      if (!response.ok) {
        throw new Error("Failed to fetch uploads");
      }
      const data: UploadMetadata[] = await response.json();
      setUploads(data);
    } catch (error: unknown) {
      console.error(error);
      setMessage(error instanceof Error ? error.message : "Failed to load uploads");
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchUploads();
  }, []);

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    if (!file) {
      setMessage("Select a file before uploading.");
      return;
    }

    setIsUploading(true);
    setMessage(null);

    const formData = new FormData();
    formData.append("file", file);

    try {
      const response = await fetch(`${API_BASE}/uploads`, {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        const body = await response.json();
        throw new Error(body.detail || "Upload failed");
      }

      const data: UploadMetadata = await response.json();
      setMessage(`Uploaded ${data.filename}`);
      setFile(null);
      setUploads((current) => [data, ...current]);
    } catch (error: unknown) {
      setMessage(error instanceof Error ? error.message : "Upload failed");
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <section style={{ display: "grid", gap: 24, maxWidth: 720 }}>
      <form onSubmit={handleSubmit} style={{ display: "grid", gap: 16 }}>
        <label style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          Select GeoTIFF / orthophoto
          <input
            type="file"
            accept=".tif,.tiff,.jp2,.png,.jpg,.jpeg"
            onChange={(event) => setFile(event.target.files?.[0] ?? null)}
          />
        </label>
        <button type="submit" disabled={!file || isUploading}>
          {isUploading ? "Uploading…" : "Upload file"}
        </button>
        {message ? <p>{message}</p> : null}
      </form>

      <div>
        <h2>Recent uploads</h2>
        {isLoading ? (
          <p>Loading uploads…</p>
        ) : uploads.length === 0 ? (
          <p>No uploads yet.</p>
        ) : (
          <table style={{ width: "100%", borderCollapse: "collapse" }}>
            <thead>
              <tr>
                <th style={{ textAlign: "left", padding: 8 }}>Filename</th>
                <th style={{ textAlign: "left", padding: 8 }}>Size</th>
                <th style={{ textAlign: "left", padding: 8 }}>Status</th>
                <th style={{ textAlign: "left", padding: 8 }}>Uploaded</th>
              </tr>
            </thead>
            <tbody>
              {uploads.map((upload) => (
                <tr key={upload.id}>
                  <td style={{ padding: 8 }}>{upload.filename}</td>
                  <td style={{ padding: 8 }}>{upload.sizeBytes.toLocaleString()} bytes</td>
                  <td style={{ padding: 8 }}>{upload.status}</td>
                  <td style={{ padding: 8 }}>{new Date(upload.createdAt).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </section>
  );
}
