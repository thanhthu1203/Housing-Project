/**
 * Approximate neighbourhood centres for Ames, Iowa (decimal degrees).
 * The Ames Housing source has NO latitude/longitude, so these are hand-placed
 * estimates of each neighbourhood's general position. They are for a schematic map,
 * not survey data. Replace them with geocoded values to get a true map.
 * Gilbert is a separate town north of Ames; it is drawn closer than it really is.
 */
export const NEIGHBORHOOD_GEO = {
  NAmes: { label: 'North Ames', lat: 42.047, lon: -93.62 },
  NWAmes: { label: 'Northwest Ames', lat: 42.048, lon: -93.652 },
  NoRidge: { label: 'Northridge', lat: 42.058, lon: -93.645 },
  NridgHt: { label: 'Northridge Heights', lat: 42.06, lon: -93.657 },
  StoneBr: { label: 'Stone Brook', lat: 42.063, lon: -93.634 },
  Gilbert: { label: 'Gilbert (nearby town)', lat: 42.085, lon: -93.65 },
  Somerst: { label: 'Somerset', lat: 42.055, lon: -93.672 },
  Veenker: { label: 'Veenker', lat: 42.041, lon: -93.652 },
  GrnHill: { label: 'Green Hills', lat: 42.043, lon: -93.678 },
  Sawyer: { label: 'Sawyer', lat: 42.034, lon: -93.69 },
  SawyerW: { label: 'Sawyer West', lat: 42.029, lon: -93.702 },
  ClearCr: { label: 'Clear Creek', lat: 42.025, lon: -93.678 },
  CollgCr: { label: 'College Creek', lat: 42.019, lon: -93.675 },
  Greens: { label: 'Greens', lat: 42.027, lon: -93.667 },
  Edwards: { label: 'Edwards', lat: 42.02, lon: -93.665 },
  SWISU: { label: 'South & West of ISU', lat: 42.016, lon: -93.654 },
  Timber: { label: 'Timberland', lat: 42.01, lon: -93.685 },
  Landmrk: { label: 'Landmark', lat: 42.012, lon: -93.668 },
  Crawfor: { label: 'Crawford', lat: 42.028, lon: -93.638 },
  BrkSide: { label: 'Brookside', lat: 42.032, lon: -93.628 },
  OldTown: { label: 'Old Town', lat: 42.033, lon: -93.617 },
  IDOTRR: { label: 'Iowa DOT & Rail Road', lat: 42.025, lon: -93.62 },
  Blmngtn: { label: 'Bloomington Heights', lat: 42.015, lon: -93.627 },
  MeadowV: { label: 'Meadow Village', lat: 42.007, lon: -93.637 },
  Mitchel: { label: 'Mitchell', lat: 42.012, lon: -93.6 },
  Blueste: { label: 'Bluestem', lat: 42.05, lon: -93.638 },
  BrDale: { label: 'Briardale', lat: 42.053, lon: -93.608 },
  NPkVill: { label: 'Northpark Villa', lat: 42.057, lon: -93.6 },
};
/** Reference marks for orientation only (also approximate). */
export const LANDMARKS = [
  { label: 'Iowa State University', lat: 42.0267, lon: -93.6465, kind: 'campus' },
];
