export interface UploadMetadata {
  id: string;
  filename: string;
  contentType: string;
  sizeBytes: number;
  storagePath: string;
  status: "received" | "validating" | "ready" | "failed";
  createdAt: string;
}
