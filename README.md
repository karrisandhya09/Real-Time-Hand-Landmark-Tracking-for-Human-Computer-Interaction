# Real-Time Hand Landmark Tracking For HCI

This project implements hand gesture control for computer interfaces (Mouse, Volume, Brightness, etc.).

## How to use on another laptop

If you want to run this project on a different computer, follow these steps:

1.  **Copy the project files**: Copy only the `.py` files, `requirements.txt`, and this `README.md`.
2.  **❌ DO NOT COPY**:
    *   `.venv` folder
    *   `build` folder
    *   `dist` folder
    *   `__pycache__` folder
    These folders contain paths specific to the original laptop and will cause errors on a new machine.

3.  **Setup on the new laptop**:
    *   Open a terminal in the project folder.
    *   Create a new virtual environment:
        ```bash
        python -m venv .venv
        ```
    *   Activate the virtual environment:
        *   Windows: `.venv\Scripts\activate`
        *   Mac/Linux: `source .venv/bin/activate`
    *   Install the required libraries:
        ```bash
        pip install -r requirements.txt
        ```
    *   Run the application:
        ```bash
        python main.py
        ```

## Gestures Reference
See the **GESTURE GUIDE** button in the application for a full list of supported gestures.
