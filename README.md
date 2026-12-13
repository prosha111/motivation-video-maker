# Motivation Video Maker

A free starter project for creating motivational videos on Windows.

## Current 2D prototype
The existing `main.py` app creates a simple 2D animated scene. It is useful for testing the export pipeline, but it is not the final visual style.

## New 3D story prototype
The new `blender_movie.py` script builds a stylized 3D scene in Blender with:
- One consistent hooded hero character.
- A simple looping walk cycle and forward movement.
- A cinematic night city, distant mountains, lighting and title cards.
- Vertical 9:16 H.264 MP4 output.

This is a procedural 3D prototype, not AI-generated character animation or a production-quality film. It uses basic 3D geometry. The next iterations can improve the model, facial/body animation, camera cuts, environments and story beats.

## Requirements for 3D rendering
1. Install Blender 4.x from https://www.blender.org/download/ .
2. Download this repository with **Code → Download ZIP** and extract it.
3. Open Blender once to confirm it starts.
4. In Blender, choose **Scripting**, open `blender_movie.py`, then click **Run Script**.
5. The script renders `motivation_3d.mp4` in Blender's current working directory (the output path printed in Blender's console).

Rendering can take several minutes and depends on your computer.

## Existing Windows app
1. Install Python 3.11 or newer from https://www.python.org/downloads/ .
2. Run `install.bat` once.
3. Run `run.bat` to open the original 2D test app.

## Files
- `main.py` — original 2D test app.
- `blender_movie.py` — new procedural 3D story scene.
- `requirements.txt` — Python packages for the 2D app.
- `install.bat`, `run.bat` — Windows launchers for the 2D app.
