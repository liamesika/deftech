import UploadForm from "../components/UploadForm";

export default function Home() {
  return (
    <main style={{ padding: 24, fontFamily: "system-ui, sans-serif" }}>
      <h1>Geo Platform MVP</h1>
      <p>Upload an orthophoto to begin the GIS ingestion workflow.</p>
      <UploadForm />
    </main>
  );
}
