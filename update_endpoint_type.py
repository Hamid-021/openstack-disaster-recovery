#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Update endpoint_type to interface in configuration files.
Maps: publicURL -> public, internalURL -> internal, adminURL -> admin
"""

import os
import re

# Configuration files to update
CONFIG_FILES = [
    'etc/dragon/dragon.conf',
    'tools/config/sample_conf_files/dragon.conf.sample',
    'tools/build_rpm/SOURCES/dragon.conf',
    'tools/build_rpm/SOURCES/dragon-dist.conf'
]

def update_config_file(filepath):
    """Update endpoint_type references to interface in config file."""
    if not os.path.exists(filepath):
        print(f"SKIP: {filepath} (not found)")
        return 0
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    original_content = content
    replacements = 0
    
    # Replace endpoint_type comments/options with interface
    # Pattern 1: #endpoint_type=publicURL -> #interface=public
    if re.search(r'#endpoint_type=publicURL', content):
        content = re.sub(r'#endpoint_type=publicURL', '#interface=public', content)
        replacements += len(re.findall(r'#endpoint_type=publicURL', original_content))
        print(f"  + publicURL -> public")
    
    # Pattern 2: #endpoint_type=internalURL -> #interface=internal
    if re.search(r'#endpoint_type=internalURL', content):
        content = re.sub(r'#endpoint_type=internalURL', '#interface=internal', content)
        replacements += len(re.findall(r'#endpoint_type=internalURL', original_content))
        print(f"  + internalURL -> internal")
    
    # Pattern 3: #endpoint_type=adminURL -> #interface=admin
    if re.search(r'#endpoint_type=adminURL', content):
        content = re.sub(r'#endpoint_type=adminURL', '#interface=admin', content)
        replacements += len(re.findall(r'#endpoint_type=adminURL', original_content))
        print(f"  + adminURL -> admin")
    
    # Pattern 4: endpoint_type=publicURL (uncommented) -> interface=public
    if re.search(r'^\s*endpoint_type=publicURL', content, re.MULTILINE):
        content = re.sub(r'^\s*endpoint_type=publicURL', 'interface=public', content, flags=re.MULTILINE)
        replacements += len(re.findall(r'^\s*endpoint_type=publicURL', original_content, re.MULTILINE))
        print(f"  + Uncommented: publicURL -> public")
    
    # Update comments that reference endpoint_type
    # Pattern 5: Update comment text
    if re.search(r'Type of endpoint in Identity service catalog', content):
        content = re.sub(
            r'Type of endpoint in Identity service catalog to use for\n# communication with the OpenStack service\.',
            'Interface type in Identity service catalog to use for\n# communication with the OpenStack service.',
            content
        )
        print(f"  + Updated documentation comment")
    
    if content != original_content:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        return replacements
    
    return 0

def main():
    print("Updating endpoint_type -> interface in Dragon configuration files...")
    print()
    
    total_replacements = 0
    for config_file in CONFIG_FILES:
        print(f"Updating {config_file}...")
        count = update_config_file(config_file)
        if count > 0:
            print(f"  ✓ {count} replacements made")
        print()
        total_replacements += count
    
    print(f"✓ Complete! Total replacements: {total_replacements}")

if __name__ == '__main__':
    main()
