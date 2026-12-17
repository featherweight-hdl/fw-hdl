package wr_eng_top_types_pkg;

  typedef struct packed {
    bit [15:0] addr;
    bit [7:0] len;
  } wr_aw_t;

  typedef struct packed {
    bit [31:0] data;
    bit [3:0] keep;
    bit last;
    bit [7:0] id;
    bit [7:0] dest;
    bit user;
  } wr_axis_t;

  typedef struct packed {
    bit [15:0] addr;
    bit [19:0] len;
    bit [7:0] tag;
  } wr_desc_t;

  typedef struct packed {
    bit [19:0] len;
    bit [7:0] tag;
    bit [7:0] id;
    bit [7:0] dest;
    bit user;
    bit last;
  } wr_ent_t;

  typedef struct packed {
    bit [31:0] data;
    bit [3:0] strb;
    bit last;
  } wr_w_t;

  typedef struct packed {
    bit [1:0] resp;
  } wr_b_t;

  typedef struct packed {
    bit [19:0] len;
    bit [7:0] tag;
    bit [7:0] id;
    bit [7:0] dest;
    bit user;
    bit [3:0] error;
  } wr_sts_t;

endpackage : wr_eng_top_types_pkg
