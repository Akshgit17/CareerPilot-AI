import { MotionConfig } from "motion/react";
import { AppRoutes } from "./app.routes.jsx";
import { AuthProvider } from "./feature/auth/auth.context.jsx";
import { InterviewProvider } from "./feature/interview/interview.context.jsx";

function App() {
    return (
        <MotionConfig reducedMotion="user">
            <AuthProvider>
                <InterviewProvider>
                    <AppRoutes />
                </InterviewProvider>
            </AuthProvider>
        </MotionConfig>
    );
}

export default App;
