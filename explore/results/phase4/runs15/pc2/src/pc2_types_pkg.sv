package pc2_types_pkg;
    typedef struct packed { logic [7:0] n; logic [31:0] base; logic [31:0] step; } cmd_t;
    typedef struct packed { logic last; logic [31:0] v; } itm_t;
    typedef struct packed { logic [31:0] sum; logic [7:0] cnt; } res_t;
endpackage
