export type RuleStatus = "valid" | "needs_review" | "invalid";
export type ClassificationLevel = "public" | "internal" | "restricted";

export interface FeatureClassBase {
  status: RuleStatus;
  confidence: number;
  sourceDate: string;
  detectionModel: string;
  liaRulesVersion: string;
  classificationLevel: ClassificationLevel;
}

export interface FeatureBase extends FeatureClassBase {
  id: string;
  uploadId?: string;
  createdAt: string;
}

export interface FeatureBaseCreate extends FeatureClassBase {
  uploadId?: string;
}

export interface PointGeometry {
  type: "Point";
  coordinates: [number, number] | [number, number, number];
}

export interface LineStringGeometry {
  type: "LineString";
  coordinates: Array<[number, number] | [number, number, number]>;
}

export interface PolygonGeometry {
  type: "Polygon";
  coordinates: Array<Array<[number, number] | [number, number, number]>>;
}

export interface BuildingPolygonFeatureCreate extends FeatureBaseCreate {
  geometry: PolygonGeometry;
  buildingType?: "residential" | "commercial" | "industrial" | "public";
  heightM?: number;
  floorsEst?: number;
}

export interface BuildingPolygonFeature extends FeatureBase {
  geometry: PolygonGeometry;
  buildingType?: "residential" | "commercial" | "industrial" | "public";
  heightM?: number;
  floorsEst?: number;
}

export interface RoadPolylineFeatureCreate extends FeatureBaseCreate {
  geometry: LineStringGeometry;
  roadClass?: "primary" | "secondary" | "tertiary" | "local";
  surfaceType?: "asphalt" | "concrete" | "gravel" | "dirt";
}

export interface RoadPolylineFeature extends FeatureBase {
  geometry: LineStringGeometry;
  roadClass?: "primary" | "secondary" | "tertiary" | "local";
  surfaceType?: "asphalt" | "concrete" | "gravel" | "dirt";
}

export interface LightingPointFeatureCreate extends FeatureBaseCreate {
  geometry: PointGeometry;
  fixtureType?: "lamp_post" | "street_light" | "flood_light";
  wattageEst?: number;
}

export interface LightingPointFeature extends FeatureBase {
  geometry: PointGeometry;
  fixtureType?: "lamp_post" | "street_light" | "flood_light";
  wattageEst?: number;
}

export interface UploadRead {
  id: string;
  filename: string;
  contentType: string;
  sizeBytes: number;
  storagePath: string;
  status: "received" | "validating" | "ready" | "failed";
  createdAt: string;
}

export type AnyFeatureCreate =
  | BuildingPolygonFeatureCreate
  | RoadPolylineFeatureCreate
  | LightingPointFeatureCreate;

export type AnyFeature =
  | BuildingPolygonFeature
  | RoadPolylineFeature
  | LightingPointFeature;
