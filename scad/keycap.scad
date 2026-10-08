// Parametric profiles, ANSI sizes, and single/split construction. Dimensions in mm.
// +X right, +Y rear, +Z up; skirt bottom Z=0. See docs/calibration.md.
width_u = 1;
depth_u = 1;
row = 3;
key_pitch = 19.05;
base_width = 18.2;
base_depth = 18.2;
top_width = 13.8;
top_depth = 14.4;
height = 9.4;
top_tilt = 5;
corner_radius = 0.8;
corner_shape = "round"; // [round,chamfered]
wall = 1.2;
roof = 1.6;
dish_depth = 0.7; // 0 produces a flat top for either dish shape.
dish_shape = "cylindrical"; // [cylindrical,spherical]
stem_diameter = 6.2;
stem_bottom = 0; // Flush mount and skirt; compare front-down and upright without a floating mount.
socket_span = 4.1;
socket_arm = 1.17;
socket_depth = 3.8;
socket_fit = 0.1; // Total addition to each cross dimension, NOT per-side clearance.
stabilizer_spacing = 0; // Center-to-center mm; 0 disables auxiliary mounts.
stabilizer_axis = "x"; // [x,y]
stabilizer_fit = 0.1;
entry_chamfer = 0.15;
construction = "single"; // [single,split]
assembly_clearance = 0.15; // Per-side XY gap, independent of socket fit.
glue_gap = 0.1; // Axial gap below roof; perimeter stops set the seated height.
carrier_thickness = 1.0;
bridge_width = 0; // 0 disables stencil grid; used only for insert/window modes.
bridge_pitch = 2.4;
legend_mode = "recessed"; // [blank,recessed,raised,multicolor,insert,window]
legend = "A";
legend_font = "Liberation Sans:style=Bold";
legend_size = 5;
legend_width = 0; // 0 uses font size; positive values fit text into width x size.
legend_depth = 0.6;
legend_height = 0.6; // Raised relief measured along upright Z.
legend_x = 0;
legend_y = 0;
orientation = "front"; // [front,upright]
part = "assembled"; // [assembled,body,legend,shell,carrier]

$fn = 64;
bw = base_width + (width_u-1)*key_pitch;
bd = base_depth + (depth_u-1)*key_pitch;
tw = top_width + (width_u-1)*key_pitch;
td = top_depth + (depth_u-1)*key_pitch;
mounts = stabilizer_spacing == 0 ? [[0,0]] :
    concat([[0,0]], [for(side=[-1,1]) stabilizer_axis == "x" ?
        [side*stabilizer_spacing/2,0] : [0,side*stabilizer_spacing/2]]);
eps = 0.01;
split_z = height-dish_depth-abs(tan(top_tilt))*td/2-roof;
carrier_top = split_z-glue_gap;
carrier_bottom = carrier_top-carrier_thickness;
pocket_w = tw-2*wall;
pocket_d = td-2*wall;
split_legend = legend_mode == "insert" || legend_mode == "window";
rim_front_height = height - tan(top_tilt)*td/2;
front_slope = (bd-td)/2/rim_front_height;
front_angle = 90 + atan(front_slope);
dish_radius = dish_depth == 0 ? 1 : (tw*tw+(dish_shape == "spherical" ? td*td : 0))/(8*dish_depth) + dish_depth/2;
cross_span = socket_span + socket_fit;
cross_arm = socket_arm + socket_fit;

assert(row >= 0 && row <= 5 && floor(row) == row, "Invalid row.");
assert(width_u >= 1 && width_u <= 6.25 && floor(width_u*4) == width_u*4 && (depth_u == 1 || (depth_u == 2 && width_u == 1)), "Unsupported key dimensions.");
assert(stabilizer_spacing >= 0 && (stabilizer_axis == "x" || stabilizer_axis == "y"), "Invalid stabilizers.");
assert(stabilizer_spacing == 0 || (stabilizer_spacing > 2*stem_diameter && stabilizer_spacing/2+stem_diameter/2+wall < (stabilizer_axis == "x" ? tw : td)/2), "Stabilizers intersect mounts or walls.");
assert(orientation == "front" || orientation == "upright", "Unsupported orientation.");
assert(construction == "single" || construction == "split", "Unsupported construction.");
assert(legend_mode == "blank" || legend_mode == "recessed" || legend_mode == "multicolor" || legend_mode == "raised" || split_legend, "Unsupported legend mode.");
assert(!split_legend || construction == "split", "Insert/window require split construction.");
assert(construction != "split" || legend_mode != "multicolor", "Use insert for separately printed colors.");
assert(part == "assembled" || (construction == "split" ? (part == "shell" || part == "carrier") : (part == "body" || part == "legend")), "Unsupported part for construction.");
assert(assembly_clearance >= .05 && assembly_clearance <= .4 && glue_gap >= 0 && glue_gap <= .3 && carrier_thickness >= .8 && carrier_thickness <= 2, "Invalid assembly clearance/plate.");
assert(bridge_width == 0 || (bridge_width >= .8 && bridge_pitch >= bridge_width+1.2 && bridge_pitch <= 10), "Invalid stencil grid.");
assert(construction != "split" || (carrier_bottom > stem_bottom+socket_depth+.8 &&
       (stabilizer_axis == "x" ? pocket_w : pocket_d)/2-assembly_clearance > stabilizer_spacing/2+stem_diameter/2+.8), "Carrier too low or too small for mounts.");
assert(!split_legend || (abs(legend_x)+(legend_width > 0 ? legend_width/2 : legend_size) < pocket_w/2-assembly_clearance-1 &&
       abs(legend_y)+(legend_width > 0 ? legend_size/2 : legend_size) < pocket_d/2-assembly_clearance-1), "Legend must stay inside carrier bonding rim.");
assert(!split_legend || legend_x+(legend_width > 0 ? legend_width/2 : legend_size)+legend_y+(legend_width > 0 ? legend_size/2 : legend_size) <
       (pocket_w+pocket_d)/2-2-sqrt(2)*(assembly_clearance+.8), "Legend overlaps keyed corner bonding rim.");
assert(part != "legend" || legend_mode == "multicolor", "Legend part requires multicolor mode.");
assert(base_width < key_pitch && base_depth < key_pitch, "Cap must fit the key pitch.");
assert(top_width < base_width && top_depth < base_depth, "Shell must taper inward.");
assert(corner_shape == "round" || corner_shape == "chamfered", "Unsupported corner shape.");
assert(dish_shape == "cylindrical" || dish_shape == "spherical", "Unsupported dish shape.");
assert(dish_shape != "spherical" || dish_depth <= min(top_width,top_depth)/4, "Spherical dish is too deep.");
assert(legend_height >= .2 && legend_height <= 1.2, "Raised legend height must be 0.2 to 1.2 mm.");
assert(construction != "split" || corner_radius <= wall, "Split keyed pocket requires corner_radius <= wall.");
assert(corner_radius > 0 && corner_radius < min(top_width,top_depth)/2, "Invalid corner radius.");
assert(wall >= 0.8 && roof >= 0.8 && wall < min(top_width,top_depth)/4, "Invalid shell thickness.");
assert(dish_depth >= 0 && dish_depth < top_width/2 && abs(top_tilt) <= 12, "Invalid dish/tilt.");
assert(height-abs(tan(top_tilt))*td/2 > roof + dish_depth + 1, "Insufficient front height.");
assert(stem_bottom >= 0 && socket_depth > 0 && entry_chamfer >= 0 && entry_chamfer <= 0.3, "Invalid mount depth/chamfer.");
assert(socket_depth > entry_chamfer+eps, "Socket must be deeper than the entry chamfer.");
assert(cross_arm > 0 && cross_span > cross_arm, "Invalid socket cross.");
assert(stem_diameter/2 - sqrt(pow(cross_span/2+entry_chamfer,2)+pow(cross_arm/2+entry_chamfer,2)) >= 0.6,
       "Socket leaves less than 0.6 mm around the mount.");
assert(stabilizer_spacing == 0 || (socket_arm+stabilizer_fit > 0 &&
       stem_diameter/2-sqrt(pow((socket_span+stabilizer_fit)/2+entry_chamfer,2)+pow((socket_arm+stabilizer_fit)/2+entry_chamfer,2)) >= .6), "Invalid stabilizer fit/wall.");
assert(stem_diameter+2*wall < min(top_width,top_depth), "Mount intersects cavity walls.");
assert(stem_bottom+socket_depth+0.8 < height-dish_depth-abs(tan(top_tilt))*(stem_diameter/2+(stabilizer_axis == "y" ? stabilizer_spacing/2 : 0))-((legend_mode == "recessed" || legend_mode == "multicolor") ? legend_depth : 0),
       "Socket approaches the typing surface.");
assert(stem_bottom < height-dish_depth-roof-abs(tan(top_tilt))*(stem_diameter/2+(stabilizer_axis == "y" ? stabilizer_spacing/2 : 0)), "Mount cannot meet roof.");
assert(legend_mode == "blank" || (len(legend) >= 1 && len(legend) <= 12 && legend_size > 0 && (split_legend || legend_mode == "raised" || (legend_depth > 0 && roof-legend_depth >= 0.8))),
       "Use a short legend and retain at least 0.8 mm of roof below it.");
assert(legend_width >= 0 && (legend_mode == "blank" || len(legend) == 1 || legend_width > 0), "Text legends require legend_width.");
assert(abs(legend_x)+(legend_width > 0 ? legend_width/2 : legend_size) < tw/2-corner_radius-.5 &&
       abs(legend_y)+(legend_width > 0 ? legend_size/2 : legend_size) < td/2-corner_radius-.5, "Legend position/size is outside the safe area.");

function outline(w,d,r) = [for (q=[0:3], j=[0:(corner_shape == "chamfered" ? 1 : 8)])
    let(a=90*q+90*j/(corner_shape == "chamfered" ? 1 : 8), cx=(q==0 || q==3 ? 1 : -1)*(w/2-r),
        cy=(q<2 ? 1 : -1)*(d/2-r)) [cx+r*cos(a),cy+r*sin(a)]];

// Matching contours make an exact planar front face, without a sacrificial raft.
module tapered_solid(bw,bd,tw,td,zbottom,ztop,r) {
    b = outline(bw,bd,r);
    t = outline(tw,td,r);
    n = len(b);
    polyhedron(
        points=concat([for(p=b) [p[0],p[1],zbottom]],
                      [for(p=t) [p[0],p[1],ztop+tan(top_tilt)*p[1]]], [[0,0,zbottom],[0,0,ztop]]),
        faces=concat([for(i=[0:n-1]) [2*n,(i+1)%n,i]], [for(i=[0:n-1]) [2*n+1,n+i,n+(i+1)%n]],
                     [for(i=[0:n-1]) each [[i,(i+1)%n,n+(i+1)%n],[i,n+(i+1)%n,n+i]]]), convexity=10);
}

module dish_cutter(zshift=0) {
    if(dish_depth > 0) multmatrix([[1,0,0,0],[0,1,0,0],[0,tan(top_tilt),1,0],[0,0,0,1]])
        translate([0,0,height+zshift+dish_radius-dish_depth])
            if(dish_shape == "cylindrical")
                rotate([90,0,0]) cylinder(r=dish_radius,h=bd*3,center=true,$fn=max(256,ceil(360/(2*acos(1-0.01/dish_radius)))));
            else {
                // A height-field cutter avoids the many invisible faces of a full sphere.
                // Use the expanded top diagonal as the virtual rim, and cover the skirt.
                steps = 2*ceil(max(12,sqrt(2*dish_depth/.01))/2);
                points = [for(j=[0:steps], i=[0:steps])
                    let(x=bw*(i/steps-.5), y=bd*(j/steps-.5))
                    [x,y,-sqrt(max(0,dish_radius*dish_radius-x*x-y*y))]];
                edge = concat([for(i=[0:steps-1]) i],
                    [for(j=[0:steps-1]) j*(steps+1)+steps],
                    [for(i=[steps:-1:1]) steps*(steps+1)+i],
                    [for(j=[steps:-1:1]) j*(steps+1)]);
                n = len(points);
                polyhedron(points=concat(points,
                    [for(k=edge) [points[k][0],points[k][1],height*3]], [[0,0,height*3]]),
                    faces=concat(
                        [for(j=[0:steps-1],i=[0:steps-1]) let(k=j*(steps+1)+i)
                            each [[k,k+steps+2,k+1],[k,k+steps+1,k+steps+2]]],
                        [for(k=[0:len(edge)-1]) let(next=(k+1)%len(edge))
                            each [[edge[k],edge[next],n+next,n+k], [n+k,n+next,n+len(edge)]]]),convexity=10);
            }
}

module outside() {
    difference() {
        tapered_solid(bw,bd,tw,td,0,height,corner_radius);
        dish_cutter();
    }
}

module cavity() {
    difference() {
        tapered_solid(bw-2*wall,bd-2*wall,
                      tw-2*wall,td-2*wall,-eps,height-roof,
                      max(0.2,corner_radius-wall));
        dish_cutter(-roof);
    }
}

module cross_section(extra=0,fit=socket_fit) {
    offset(delta=extra) union() {
        square([socket_span+fit,socket_arm+fit],center=true);
        square([socket_arm+fit,socket_span+fit],center=true);
    }
}

module socket(fit=socket_fit) {
    translate([0,0,stem_bottom-eps]) linear_extrude(height=socket_depth+eps) cross_section(fit=fit);
    if(entry_chamfer > 0)
        hull() {
            translate([0,0,stem_bottom-eps]) linear_extrude(height=eps) cross_section(entry_chamfer,fit);
            translate([0,0,stem_bottom+entry_chamfer]) linear_extrude(height=eps) cross_section(fit=fit);
        }
}

module legend_text() {
    if(legend_width > 0)
        resize([legend_width,legend_size]) text(legend,size=legend_size,font=legend_font,halign="center",valign="center");
    else text(legend,size=legend_size,font=legend_font,halign="center",valign="center");
}

// Cut a surface-following band: recess depth is measured along the key's Z axis.
module legend_cut() {
    intersection() {
        translate([legend_x,legend_y,-eps]) linear_extrude(height=height*3)
            legend_text();
        // Guard exotic font outlines from cutting the side walls.
        translate([0,0,height]) cube([tw-2*corner_radius-1,
                                     td-2*corner_radius-1,height*3],center=true);
        difference() {
            outside();
            translate([0,0,-legend_depth]) outside();
        }
    }
}

module blank_keycap() {
    difference() {
        union() {
            difference() { outside(); cavity(); }
            for(pos=mounts) intersection() {
                outside();
                translate([pos[0],pos[1],stem_bottom]) cylinder(d=stem_diameter,h=height*2);
            }
        }
        for(i=[0:len(mounts)-1]) translate([mounts[i][0],mounts[i][1],0])
            socket(i == 0 ? socket_fit : stabilizer_fit);
    }
}

// The same volume defines both the body pocket and its flush material insert.
module legend_volume() {
    intersection() { blank_keycap(); legend_cut(); }
}

module raised_legend() {
    intersection() {
        translate([legend_x,legend_y,0]) linear_extrude(height=height*3) legend_text();
        translate([0,0,height]) cube([tw-2*corner_radius-1,td-2*corner_radius-1,height*3],center=true);
        difference() {
            translate([0,0,legend_height]) outside();
            // Tiny overlap avoids coplanar-only attachment to the cap.
            translate([0,0,-eps]) outside();
        }
    }
}

module keycap_body() {
    union() {
        difference() {
            blank_keycap();
            if(legend_mode == "recessed" || legend_mode == "multicolor") legend_volume();
        }
        if(legend_mode == "raised") raised_legend();
    }
}

module keycap() {
    if(part == "legend") legend_volume();
    else if(part == "body" || legend_mode != "multicolor") keycap_body();
    else {
        color("SlateGray") render() keycap_body();
        color("Ivory") render() legend_volume();
    }
}

// A clipped rear-right corner keys the carrier orientation. The pocket widens
// toward the open underside, so the whole carrier has a straight +Z insertion path.
module carrier_outline(inset=0) {
    offset(delta=-inset) polygon([
        [-pocket_w/2,-pocket_d/2], [pocket_w/2,-pocket_d/2],
        [pocket_w/2,pocket_d/2-2], [pocket_w/2-2,pocket_d/2],
        [-pocket_w/2,pocket_d/2]]);
}

module split_cavity() {
    hull() {
        translate([0,0,-eps]) linear_extrude(height=eps)
            polygon(outline(bw-2*wall,bd-2*wall,max(.2,corner_radius-wall)));
        translate([0,0,carrier_bottom]) linear_extrude(height=eps) carrier_outline();
    }
    translate([0,0,carrier_bottom]) linear_extrude(height=split_z-carrier_bottom)
        carrier_outline();
}

// Full-height bridges keep islands attached AND leave a straight insertion path.
module stencil_outline() {
    difference() {
        translate([legend_x,legend_y]) legend_text();
        if(bridge_width > 0) {
            for(x=[-ceil(tw/bridge_pitch):ceil(tw/bridge_pitch)])
                translate([legend_x+x*bridge_pitch,0]) square([bridge_width,bd*2],center=true);
            for(y=[-ceil(td/bridge_pitch):ceil(td/bridge_pitch)])
                translate([0,legend_y+y*bridge_pitch]) square([bw*2,bridge_width],center=true);
        }
    }
}

module split_shell() {
    if(legend_mode == "raised") raised_legend();
    difference() {
        outside();
        split_cavity();
        if(split_legend) translate([0,0,-eps]) linear_extrude(height=height*3) stencil_outline();
        else if(legend_mode == "recessed") legend_cut();
    }
}

module split_carrier() {
    difference() {
        union() {
            translate([0,0,carrier_bottom]) linear_extrude(height=carrier_thickness)
                carrier_outline(assembly_clearance);
            // A 0.8 mm perimeter seating rim fixes height while retaining an
            // axial glue gap over the rest of the plate. It avoids the glyphs.
            if(glue_gap > 0) translate([0,0,carrier_top-eps]) linear_extrude(height=glue_gap+eps)
                difference() { carrier_outline(assembly_clearance); carrier_outline(assembly_clearance+.8); }
            for(pos=mounts) translate([pos[0],pos[1],stem_bottom])
                cylinder(d=stem_diameter,h=carrier_top-stem_bottom);
            if(legend_mode == "insert") intersection() {
                outside();
                translate([0,0,carrier_top-eps]) linear_extrude(height=height*2)
                    offset(delta=-assembly_clearance) stencil_outline();
            }
        }
        for(i=[0:len(mounts)-1]) translate([mounts[i][0],mounts[i][1],0])
            socket(i == 0 ? socket_fit : stabilizer_fit);
    }
}

module selected_part() {
    if(construction == "single") keycap();
    else if(part == "shell") split_shell();
    else if(part == "carrier") split_carrier();
    else {
        color("SlateGray") render() split_shell();
        color("Ivory") render() split_carrier();
    }
}

// Insert carriers stand on their flat front plate edge. Other carriers print
// roof-side down with sockets facing up. Upright preserves assembly coordinates.
if(orientation == "front" && construction == "split" && part == "carrier") {
    if(legend_mode == "insert")
        translate([0,0,pocket_d/2-assembly_clearance]) rotate([90,0,0]) selected_part();
    else translate([0,0,split_z]) rotate([180,0,0]) selected_part();
}
else if(orientation == "front")
    translate([0,0,bd/2*sin(front_angle)]) rotate([front_angle,0,0]) selected_part();
else selected_part();
