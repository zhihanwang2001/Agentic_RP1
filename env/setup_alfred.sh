#!/bin/bash

echo "=========================================="
echo "ALFRED Environment Setup"
echo "=========================================="
echo ""

# Create alfred directory structure
ALFRED_DIR="$(dirname "$0")/alfred"
mkdir -p "$ALFRED_DIR/data"
mkdir -p "$ALFRED_DIR/data/json_2.1.0"
mkdir -p "$ALFRED_DIR/data/splits"

echo "✓ Created ALFRED directory structure"
echo ""

# Install AI2-THOR
echo "Installing AI2-THOR..."
pip install ai2thor==4.3.0 --quiet
if [ $? -eq 0 ]; then
    echo "✓ AI2-THOR installed successfully"
else
    echo "✗ Failed to install AI2-THOR"
    exit 1
fi
echo ""

# Install Xvfb for headless rendering (Linux only)
if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    echo "Checking for Xvfb (virtual display for headless mode)..."
    if ! command -v Xvfb &> /dev/null; then
        echo "Xvfb not found. Installing..."
        if command -v apt-get &> /dev/null; then
            sudo apt-get update -qq
            sudo apt-get install -y -qq xvfb
        elif command -v yum &> /dev/null; then
            sudo yum install -y -q xorg-x11-server-Xvfb
        else
            echo "WARNING: Unable to install Xvfb automatically."
            echo "Please install manually: sudo apt-get install xvfb"
        fi
    else
        echo "✓ Xvfb already installed"
    fi
    echo ""
fi

# Download ALFRED dataset (sample)
echo "Downloading ALFRED dataset..."
echo "Note: Full dataset is ~5GB. Downloading sample data for initial testing."
echo ""

# Download splits
echo "Downloading task splits..."
SPLITS_URL="https://raw.githubusercontent.com/askforalfred/alfred/master/data/splits/oct21.json"
curl -s -L "$SPLITS_URL" -o "$ALFRED_DIR/data/splits/train.json" 2>/dev/null || {
    echo "Note: Could not download official splits. Creating demo splits..."
    # Create minimal demo splits file
    cat > "$ALFRED_DIR/data/splits/train.json" << 'EOF'
[
  "pick_and_place_simple-Apple-None-DiningTable-7/trial_T20190909_050557_211252",
  "pick_heat_then_place_in_recep-AppleSliced-None-GarbageCan-18/trial_T20190908_153825_973237"
]
EOF
}
echo "✓ Task splits ready"
echo ""

# Download sample task annotations
echo "Downloading sample task annotations..."
# Create demo task data if download fails
cat > "$ALFRED_DIR/data/json_2.1.0/demo_task_1.json" << 'EOF'
{
  "task_id": "pick_and_place_simple-Apple-None-DiningTable-7/trial_T20190909_050557_211252",
  "task_type": "pick_and_place_simple",
  "turk_annotations": [
    {
      "task_desc": "Put a clean apple on the dining table",
      "high_descs": [
        "Walk to the counter",
        "Pick up the apple",
        "Walk to the dining table",
        "Put the apple on the table"
      ]
    }
  ],
  "scene": {
    "floor_plan": "FloorPlan7",
    "scene_num": 7,
    "random_seed": 211252,
    "init_action": {
      "action": "TeleportFull",
      "x": -0.25,
      "y": 0.9,
      "z": -1.5,
      "rotation": 90,
      "horizon": 0
    }
  },
  "pddl_params": {
    "object_target": "Apple",
    "parent_target": "DiningTable"
  }
}
EOF

cat > "$ALFRED_DIR/data/json_2.1.0/demo_task_2.json" << 'EOF'
{
  "task_id": "pick_heat_then_place_in_recep-AppleSliced-None-GarbageCan-18/trial_T20190908_153825_973237",
  "task_type": "pick_heat_then_place_in_recep",
  "turk_annotations": [
    {
      "task_desc": "Heat a slice of apple and put it in the trash",
      "high_descs": [
        "Walk to the counter",
        "Pick up the knife",
        "Slice the apple",
        "Pick up an apple slice",
        "Heat the apple slice in the microwave",
        "Put the heated apple slice in the trash"
      ]
    }
  ],
  "scene": {
    "floor_plan": "FloorPlan18",
    "scene_num": 18,
    "random_seed": 973237,
    "init_action": {
      "action": "TeleportFull",
      "x": 1.75,
      "y": 0.9,
      "z": -1.0,
      "rotation": 270,
      "horizon": 0
    }
  },
  "pddl_params": {
    "object_target": "AppleSliced",
    "parent_target": "GarbageCan",
    "toggle_target": "Microwave"
  }
}
EOF

echo "✓ Created demo task annotations"
echo ""

# Create extended task set (20 diverse household tasks)
cat > "$ALFRED_DIR/data/tasks_extended.json" << 'EOF'
[
  {
    "task_desc": "Put a clean apple on the dining table",
    "task_type": "pick_and_place_simple",
    "complexity": "easy"
  },
  {
    "task_desc": "Heat a slice of apple and put it in the trash",
    "task_type": "pick_heat_then_place_in_recep",
    "complexity": "medium"
  },
  {
    "task_desc": "Put a cold tomato on the kitchen counter",
    "task_type": "pick_cool_then_place_in_recep",
    "complexity": "medium"
  },
  {
    "task_desc": "Examine a book with the lamp light",
    "task_type": "look_at_obj_in_light",
    "complexity": "medium"
  },
  {
    "task_desc": "Put two apples on the dining table",
    "task_type": "pick_two_obj_and_place",
    "complexity": "hard"
  },
  {
    "task_desc": "Clean a mug and put it in the coffee maker",
    "task_type": "pick_clean_then_place_in_recep",
    "complexity": "hard"
  },
  {
    "task_desc": "Put a heated potato on the kitchen island",
    "task_type": "pick_heat_then_place_in_recep",
    "complexity": "medium"
  },
  {
    "task_desc": "Place a knife on the counter",
    "task_type": "pick_and_place_simple",
    "complexity": "easy"
  },
  {
    "task_desc": "Turn on the desk lamp",
    "task_type": "toggle_object_on",
    "complexity": "easy"
  },
  {
    "task_desc": "Put a cooled slice of bread in the fridge",
    "task_type": "pick_cool_then_place_in_recep",
    "complexity": "hard"
  },
  {
    "task_desc": "Put a heated egg in the garbage can",
    "task_type": "pick_heat_then_place_in_recep",
    "complexity": "medium"
  },
  {
    "task_desc": "Open the microwave door",
    "task_type": "open_object",
    "complexity": "easy"
  },
  {
    "task_desc": "Close the fridge door",
    "task_type": "close_object",
    "complexity": "easy"
  },
  {
    "task_desc": "Put a clean lettuce on the counter",
    "task_type": "pick_clean_then_place_in_recep",
    "complexity": "medium"
  },
  {
    "task_desc": "Put two books on the shelf",
    "task_type": "pick_two_obj_and_place",
    "complexity": "hard"
  },
  {
    "task_desc": "Turn off the television",
    "task_type": "toggle_object_off",
    "complexity": "easy"
  },
  {
    "task_desc": "Put a clean plate in the cabinet",
    "task_type": "pick_clean_then_place_in_recep",
    "complexity": "medium"
  },
  {
    "task_desc": "Heat a cup and place it on the coffee table",
    "task_type": "pick_heat_then_place_in_recep",
    "complexity": "medium"
  },
  {
    "task_desc": "Put a cold bottle of wine in the fridge",
    "task_type": "pick_cool_then_place_in_recep",
    "complexity": "medium"
  },
  {
    "task_desc": "Look at a newspaper under the floor lamp",
    "task_type": "look_at_obj_in_light",
    "complexity": "medium"
  }
]
EOF

echo "✓ Created extended task set (20 tasks)"
echo ""

# Create README
cat > "$ALFRED_DIR/README.md" << 'EOF'
# ALFRED Environment Data

This directory contains ALFRED (Action Learning From Realistic Environments and Directives) benchmark data.

## Directory Structure

```
alfred/
├── data/
│   ├── json_2.1.0/        # Task annotations
│   ├── splits/            # Train/val/test splits
│   └── tasks_extended.json # Extended task set (20 tasks)
└── README.md
```

## Dataset Information

- **Demo Tasks**: 2 sample tasks for initial testing
- **Extended Tasks**: 20 diverse household tasks
- **Full Dataset**: Download from https://github.com/askforalfred/alfred

## Task Types

1. **pick_and_place_simple**: Pick up object and place it
2. **pick_heat_then_place_in_recep**: Heat object then place it
3. **pick_cool_then_place_in_recep**: Cool object then place it
4. **pick_clean_then_place_in_recep**: Clean object then place it
5. **pick_two_obj_and_place**: Pick up two objects and place them
6. **look_at_obj_in_light**: Examine object with light
7. **toggle_object_on/off**: Turn on/off objects
8. **open/close_object**: Open/close containers

## Download Full Dataset

To download the complete ALFRED dataset (~5GB):

```bash
# Clone ALFRED repository
git clone https://github.com/askforalfred/alfred.git
cd alfred

# Download data
sh data/download_data.sh json_2.1.0
sh data/download_data.sh json_feat
```

## References

- Paper: https://arxiv.org/abs/1912.01734
- GitHub: https://github.com/askforalfred/alfred
- Website: https://askforalfred.com
EOF

echo "✓ Created README"
echo ""

# Test AI2-THOR installation
echo "Testing AI2-THOR installation..."
python3 << 'PYEOF'
try:
    import ai2thor
    print(f"✓ AI2-THOR version: {ai2thor.__version__}")
    print("✓ AI2-THOR is ready to use")
except Exception as e:
    print(f"✗ AI2-THOR test failed: {e}")
    exit(1)
PYEOF

echo ""
echo "=========================================="
echo "ALFRED Setup Complete!"
echo "=========================================="
echo ""
echo "Summary:"
echo "  - AI2-THOR installed: ✓"
echo "  - Demo tasks: 2"
echo "  - Extended tasks: 20"
echo "  - Data directory: $ALFRED_DIR/data"
echo ""
echo "Next steps:"
echo "  1. Run test script: python scripts/test_alfred.py"
echo "  2. For full dataset, see: $ALFRED_DIR/README.md"
echo ""
