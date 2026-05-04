"use client";

import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import type { JLPTLevel } from "@/lib/types";

const LEVELS: JLPTLevel[] = ["N5", "N4", "N3", "N2", "N1"];

interface LevelSelectorProps {
  value: string;
  onChange: (level: string) => void;
}

export function LevelSelector({ value, onChange }: LevelSelectorProps) {
  return (
    <Tabs value={value} onValueChange={onChange}>
      <TabsList>
        {LEVELS.map((level) => (
          <TabsTrigger key={level} value={level}>
            {level}
          </TabsTrigger>
        ))}
      </TabsList>
    </Tabs>
  );
}
