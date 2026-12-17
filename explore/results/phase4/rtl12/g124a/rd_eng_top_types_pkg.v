package rd_eng_top_types_pkg;

  typedef struct packed {
    bit [15:0] addr;
    bit [7:0] len;
  } rd_ar_t;

  typedef struct packed {
    bit [1:0] offset;
    bit [1:0] last_cycle_offset;
    bit [18:0] in_cycles;
    bit [18:0] out_cycles;
    bit bubble;
    bit [7:0] tag;
    bit [7:0] id;
    bit [7:0] dest;
    bit user;
  } rd_cmd_t;

  typedef struct packed {
    bit [15:0] addr;
    bit [19:0] len;
    bit [7:0] tag;
    bit [7:0] id;
    bit [7:0] dest;
    bit user;
  } rd_desc_t;

  typedef struct packed {
    bit [31:0] data;
    bit [3:0] keep;
    bit last;
    bit [7:0] id;
    bit [7:0] dest;
    bit user;
  } rd_axis_t;

  typedef struct packed {
    bit [31:0] data;
    bit [1:0] resp;
  } rd_r_t;

  typedef struct packed {
    bit [7:0] tag;
    bit [3:0] error;
  } rd_sts_t;

endpackage : rd_eng_top_types_pkg
