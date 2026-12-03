import { motion } from "motion/react";
import clsx from "clsx";

export function AnimatedTabs({
    items,
    activeId,
    onChange,
    orientation = "horizontal",
    layoutGroupId = "tabs-pill",
}) {
    const isVertical = orientation === "vertical";

    return (
        <div
            role="tablist"
            aria-orientation={orientation}
            className={clsx("segmented-tabs", isVertical && "segmented-tabs--vertical")}
        >
            {items.map((item) => {
                const isActive = item.id === activeId;
                return (
                    <button
                        key={item.id}
                        type="button"
                        role="tab"
                        aria-selected={isActive}
                        onClick={() => onChange(item.id)}
                        className={clsx(
                            "segmented-tabs__tab",
                            isActive && "segmented-tabs__tab--active"
                        )}
                    >
                        {isActive && (
                            <motion.span
                                layoutId={layoutGroupId}
                                className="segmented-tabs__pill"
                                transition={{ type: "spring", stiffness: 420, damping: 32 }}
                            />
                        )}
                        {item.icon}
                        <span>{item.label}</span>
                        {typeof item.count === "number" && (
                            <span className="segmented-tabs__count tabular-nums">{item.count}</span>
                        )}
                    </button>
                );
            })}
        </div>
    );
}
