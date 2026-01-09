# CS46x-Capstone-Project

A Flutter project for the CS46x Capstone course.

## 🚀 Getting Started

This project uses Flutter for the front-end and Firebase for authentication and potentially other backend services.

A few resources to get you started if this is your first Flutter project:

* [Lab: Write your first Flutter app](https://docs.flutter.dev/get-started/codelab)
* [Cookbook: Useful Flutter samples](https://docs.flutter.dev/cookbook)
* [online documentation](https://docs.flutter.dev/) (Full API reference and guides)

---

### 💻 Environment Setup (Initial)

To run this code, ensure you have the following installed:

1.  **Flutter SDK:** Download and add to your system PATH.
2.  **VS Code / Android Studio:** Install your preferred IDE and the necessary Flutter/Dart plugins.

To confirm your setup, run the following terminal command:

```
flutter doctor -v
```

### 🔐 Firebase Setup (Crucial for Login)

To test the application's login functionality and session persistence, you must use the Firebase Emulators.

1.  **Install Firebase CLI:** Install the command-line tools globally using npm:

```
npm install -g firebase-tools
```

2.  **Authenticate CLI:** Log in to Firebase through the command line:

```
firebase login
```

3.  **Project Access:** Ensure you have the necessary configuration files provided by the project lead in the correct locations (e.g., android/app/google-services.json and ios/Runner/GoogleService-Info.plist).

---

## ▶️ Running and Debugging the Application

### 1. Install Dependencies

In the root directory of the project:

```
flutter pub get
```

### 2. Testing the Authentication Flow (Recommended)

To ensure the user session caches correctly across debugging sessions (especially on the web), you must run the app using the Firebase Hosting Emulator.

* **Start the Hosting Emulator:** This launches the app on a stable local host (usually http://localhost:5000):

```
firebase emulators:start --only hosting
```

* **Access the App:** Open the provided URL (e.g., http://localhost:5000) in your web browser.

### 3. Quick Local Development

For quick UI work without needing the persistent session:

```
flutter run -d chrome
```


### 4. Deploying Live Changes

To push your latest code to the live Firebase Hosting URL:

1.  **Build the Web Artifacts:** Compile all changes into the final production bundle.

```
flutter build web
```

2.  **Deploy to Hosting:** Upload the contents of the build/web folder.

```
firebase deploy --only hosting
```
*Note: Remember to hard-refresh (Ctrl+Shift+R or Cmd+Shift+R) your live site after deployment to see changes.*

---

## 👥 Contributor Setup Notes

### Ammara Hashmi
- Verified Git and VS Code integration
- Successfully cloned the repository
- Confirmed Flutter files load and run
- Next step: test Flutter Hello World and begin UI layout

### Jackson Kelley
- Verified Git and VS Code integration
- Successfully cloned the repository
- Confirmed Flutter files load and run

### Courtlen Olmo
- Implemented Firebase authentication