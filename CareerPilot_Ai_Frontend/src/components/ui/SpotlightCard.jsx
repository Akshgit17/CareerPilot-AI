import { useRef } from "react";
import clsx from "clsx";

export function SpotlightCard({
    children,
    className,
    interactive = false,
    onClick,
    ...rest
}) {
    const ref = useRef(null);

    const handleMouseMove = (e) => {
        const el = ref.current;
        if (!el) return;
        const rect = el.getBoundingClientRect();
        el.style.setProperty("--spot-x", `${e.clientX - rect.left}px`);
        el.style.setProperty("--spot-y", `${e.clientY - rect.top}px`);
    };

    return (
        <div
            ref={ref}
            onMouseMove={handleMouseMove}
            onClick={onClick}
            className={clsx(
                "spotlight-card",
                interactive && "spotlight-card--interactive",
                className
            )}
            {...rest}
        >
            {children}
        </div>
    );
}
