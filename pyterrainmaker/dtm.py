from pathlib import Path
import subprocess
from typing import Optional


def prepare_dtm(input_path: Path, intermediate_path: Path) -> Optional[Path]:
    """Prepare DTM files with optimized settings for fast processing.

    - Reproject to EPSG:4326 (WGS84)
    - Create internal tiling for fast random access
    - Generate overviews (pyramids) for efficient multi-resolution reading
    - Use compression to reduce file size
    - Build a VRT mosaic that can be consumed by the mesh generator

    Returns:
        Path to the generated VRT when successful, otherwise ``None``.
    """
    intermediate_path.mkdir(parents=True, exist_ok=True)
    processed_files: list[Path] = []

    for dtm_file in [f for f in input_path.rglob('*') if f.is_file() and f.suffix.lower() == '.tif']:
        output_file = intermediate_path / dtm_file.name

        print(f"  Processing {dtm_file.name}...")

        interpolated_path = intermediate_path / f"{dtm_file.stem}_idw{dtm_file.suffix}"
        warp_input = dtm_file
        # try:
        #     # Fill nodata in a dedicated copy before reprojection so downstream steps
        #     # operate on the densified raster without risking in-place I/O issues.
        #     image_interpolation_idw(dtm_file, interpolated_path)
        #     warp_input = interpolated_path
        # except Exception as exc:
        #     print(f"    Warning: IDW interpolation failed for {dtm_file.name}: {exc}")

        # Reproject to EPSG:4326 with optimized settings
        gdalwarp_cmd = [
            "gdalwarp",
            "-t_srs", "EPSG:4326",           # Target projection: WGS84
            "-r", "bilinear",                 # Resampling method
            "-co", "TILED=YES",               # Internal tiling for fast access
            "-co", "BLOCKXSIZE=256",          # Tile size 256x256
            "-co", "BLOCKYSIZE=256",
            "-co", "COMPRESS=DEFLATE",        # Compression
            "-co", "PREDICTOR=2",             # Predictor for better compression
            "-co", "NUM_THREADS=ALL_CPUS",    # Use all CPUs
            "-overwrite",
            str(warp_input),
            str(output_file)
        ]
        
        result = subprocess.run(gdalwarp_cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"    Warning: gdalwarp failed for {dtm_file.name}")
            print(f"    {result.stderr}")
            if warp_input == interpolated_path and interpolated_path.exists():
                interpolated_path.unlink(missing_ok=True)
            continue

        if warp_input == interpolated_path and interpolated_path.exists():
            interpolated_path.unlink(missing_ok=True)

        processed_files.append(output_file)
        
        # Generate overviews (pyramids) for fast reading at different zoom levels
        # Using factors 2, 4, 8, 16 to match typical zoom level differences
        gdaladdo_cmd = [
            "gdaladdo",
            "-r", "average",                  # Average resampling for overviews
            "--config", "COMPRESS_OVERVIEW", "DEFLATE",  # Compress overviews
            str(output_file),
            "2", "4", "8", "16"              # Overview levels
        ]
        
        result = subprocess.run(gdaladdo_cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"    Warning: gdaladdo failed for {dtm_file.name}")
            print(f"    {result.stderr}")
        else:
            print(f"    ✓ Created optimized {dtm_file.name} with overviews")

    if not processed_files:
        print("  No optimized DTM files produced; skipping VRT creation.")
        return None

    # Write processed files to a text file for gdalbuildvrt
    vrt_path = intermediate_path / "optimized_dtm.vrt"
    filelist_path = intermediate_path / "filelist.txt"
    with filelist_path.open("w") as f:
        for path in processed_files:
            f.write(f"{path}\n")

    gdalbuildvrt_cmd = [
        "gdalbuildvrt",
        "-overwrite",
        "-input_file_list",
        str(filelist_path),
        str(vrt_path),
    ]

    print("  Building VRT mosaic...")
    result = subprocess.run(gdalbuildvrt_cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print("    Warning: gdalbuildvrt failed to create VRT mosaic")
        print(f"    {result.stderr}")
        return None

    print(f"    ✓ Created VRT mosaic {vrt_path.name}")
    return vrt_path